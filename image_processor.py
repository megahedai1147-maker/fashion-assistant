"""
image_processor.py — Clothing image analysis.

Two modes:
  1. If ANTHROPIC_API_KEY is set → uses Claude Vision for rich analysis.
  2. Fallback → PIL-based dominant-color extraction + filename heuristics.
"""

import os
import io
import json
import base64
import logging
from typing import Dict, Any, Optional
from collections import Counter

import httpx
from PIL import Image

logger = logging.getLogger(__name__)

ANTHROPIC_API_KEY = os.getenv("ANTHROPIC_API_KEY", "")
VISION_MODEL = "claude-sonnet-4-20250514"

# ── Color utilities ───────────────────────────────────────────────────────────

COLOR_MAP = {
    "black":   (0, 0, 0),
    "white":   (255, 255, 255),
    "gray":    (128, 128, 128),
    "red":     (200, 30, 30),
    "blue":    (30, 60, 180),
    "navy":    (0, 0, 128),
    "green":   (34, 139, 34),
    "yellow":  (240, 220, 50),
    "orange":  (240, 130, 30),
    "pink":    (240, 128, 160),
    "purple":  (128, 0, 128),
    "brown":   (139, 90, 43),
    "beige":   (210, 190, 160),
    "olive":   (107, 142, 35),
    "maroon":  (128, 0, 0),
    "teal":    (0, 128, 128),
    "cream":   (255, 253, 208),
    "tan":     (210, 180, 140),
    "burgundy":(128, 0, 32),
    "charcoal":(54, 69, 79),
    "khaki":   (195, 176, 145),
    "denim":   (100, 130, 180),
}


def _closest_color_name(r: int, g: int, b: int) -> str:
    best, best_dist = "gray", float("inf")
    for name, (cr, cg, cb) in COLOR_MAP.items():
        dist = (r - cr) ** 2 + (g - cg) ** 2 + (b - cb) ** 2
        if dist < best_dist:
            best, best_dist = name, dist
    return best


def _dominant_color(image: Image.Image) -> str:
    small = image.copy()
    small.thumbnail((64, 64))
    small = small.convert("RGB")
    pixels = list(small.getdata())

    # Remove near-white background pixels
    filtered = [(r, g, b) for r, g, b in pixels if not (r > 240 and g > 240 and b > 240)]
    if not filtered:
        filtered = pixels

    # Average color
    avg_r = sum(p[0] for p in filtered) // len(filtered)
    avg_g = sum(p[1] for p in filtered) // len(filtered)
    avg_b = sum(p[2] for p in filtered) // len(filtered)

    return _closest_color_name(avg_r, avg_g, avg_b)


# ── Filename heuristic ────────────────────────────────────────────────────────

TYPE_KEYWORDS = {
    "shirt": "shirt", "tshirt": "shirt", "t-shirt": "shirt", "blouse": "shirt",
    "polo": "shirt", "top": "shirt", "henley": "shirt",
    "pants": "pants", "jeans": "pants", "trousers": "pants", "chinos": "pants",
    "shorts": "pants", "joggers": "pants", "sweatpants": "pants",
    "jacket": "jacket", "coat": "jacket", "blazer": "jacket", "hoodie": "jacket",
    "sweater": "jacket", "cardigan": "jacket", "vest": "jacket", "parka": "jacket",
    "shoe": "shoes", "sneaker": "shoes", "boot": "shoes", "loafer": "shoes",
    "sandal": "shoes", "heel": "shoes", "oxford": "shoes", "trainer": "shoes",
    "hat": "accessory", "scarf": "accessory", "belt": "accessory",
    "watch": "accessory", "tie": "accessory", "bag": "accessory",
    "glasses": "accessory", "necklace": "accessory", "bracelet": "accessory",
    "dress": "dress", "skirt": "skirt", "suit": "suit",
}

STYLE_KEYWORDS = {
    "formal": "formal", "office": "formal", "dress": "formal", "business": "formal",
    "casual": "casual", "everyday": "casual", "relaxed": "casual",
    "sport": "sport", "athletic": "sport", "gym": "sport", "running": "sport",
    "street": "streetwear", "urban": "streetwear", "hip": "streetwear",
    "smart": "smart_casual", "smart-casual": "smart_casual",
}


def _guess_from_filename(filename: str) -> Dict[str, str]:
    name = filename.lower().replace("_", " ").replace("-", " ")
    result = {"clothing_type": "shirt", "style": "casual", "sub_type": None}

    for kw, ctype in TYPE_KEYWORDS.items():
        if kw in name:
            result["clothing_type"] = ctype
            result["sub_type"] = kw
            break

    for kw, style in STYLE_KEYWORDS.items():
        if kw in name:
            result["style"] = style
            break

    return result


# ── Vision API analysis ───────────────────────────────────────────────────────

ANALYSIS_PROMPT = """You are a fashion analysis AI. Analyze this clothing image and return ONLY a JSON object with these fields:
{
  "clothing_type": "<shirt|pants|jacket|shoes|accessory|dress|skirt|suit>",
  "sub_type": "<specific type like t-shirt, jeans, sneakers, etc>",
  "color_primary": "<main color name>",
  "color_secondary": "<secondary color or null>",
  "style": "<casual|formal|sport|smart_casual|streetwear>",
  "pattern": "<plain|striped|printed|checkered|floral|geometric|plaid>",
  "season": "<spring|summer|fall|winter|all>",
  "fabric": "<cotton|wool|denim|polyester|leather|silk|linen|synthetic|mixed>"
}
Return ONLY valid JSON, no markdown fences, no explanation."""


async def _analyze_with_vision(image_bytes: bytes, filename: str) -> Dict[str, Any]:
    """Call Claude Vision API for rich clothing analysis."""
    b64 = base64.b64encode(image_bytes).decode()
    ext = filename.rsplit(".", 1)[-1].lower()
    media_map = {"jpg": "image/jpeg", "jpeg": "image/jpeg", "png": "image/png",
                 "gif": "image/gif", "webp": "image/webp"}
    media_type = media_map.get(ext, "image/jpeg")

    async with httpx.AsyncClient(timeout=30) as client:
        resp = await client.post(
            "https://api.anthropic.com/v1/messages",
            headers={
                "x-api-key": ANTHROPIC_API_KEY,
                "anthropic-version": "2023-06-01",
                "content-type": "application/json",
            },
            json={
                "model": VISION_MODEL,
                "max_tokens": 400,
                "messages": [{
                    "role": "user",
                    "content": [
                        {"type": "image", "source": {"type": "base64", "media_type": media_type, "data": b64}},
                        {"type": "text", "text": ANALYSIS_PROMPT},
                    ],
                }],
            },
        )
        data = resp.json()
        text = data["content"][0]["text"].strip()
        # Strip markdown fences if present
        if text.startswith("```"):
            text = text.split("\n", 1)[1].rsplit("```", 1)[0]
        return json.loads(text)


# ── Fallback analysis ─────────────────────────────────────────────────────────

def _analyze_fallback(image_bytes: bytes, filename: str) -> Dict[str, Any]:
    """PIL-based color extraction + filename heuristics."""
    img = Image.open(io.BytesIO(image_bytes)).convert("RGB")
    color = _dominant_color(img)
    guess = _guess_from_filename(filename)

    return {
        "clothing_type": guess["clothing_type"],
        "sub_type": guess.get("sub_type"),
        "color_primary": color,
        "color_secondary": None,
        "style": guess["style"],
        "pattern": "plain",
        "season": "all",
        "fabric": None,
    }


# ── Public API ────────────────────────────────────────────────────────────────

async def analyze_clothing_image(image_bytes: bytes, filename: str) -> Dict[str, Any]:
    """
    Analyze a clothing image. Uses Vision API when available, else falls back
    to color extraction + filename heuristics.
    """
    if ANTHROPIC_API_KEY:
        try:
            result = await _analyze_with_vision(image_bytes, filename)
            logger.info("Vision analysis succeeded for %s", filename)
            return result
        except Exception as e:
            logger.warning("Vision API failed (%s), using fallback", e)

    return _analyze_fallback(image_bytes, filename)
