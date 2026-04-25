"""
outfit_engine.py — Generates outfit combinations using fashion rules.

Core logic:
  1. Filter wardrobe by style mode & occasion
  2. Build candidate outfits (top + bottom + shoes + optional accessory)
  3. Score each outfit on color harmony, style consistency, pattern balance
  4. Return top-N ranked outfits
"""

import random
import itertools
from typing import List, Dict, Any, Optional, Tuple
from collections import defaultdict

# ── Color harmony rules ──────────────────────────────────────────────────────

# Color wheel positions (0-11 like a clock)
COLOR_WHEEL = {
    "red": 0, "orange": 1, "yellow": 2, "olive": 3, "green": 4, "teal": 5,
    "blue": 6, "navy": 6, "denim": 6, "purple": 8, "pink": 10,
    "maroon": 0, "burgundy": 0,
}

NEUTRAL_COLORS = {"black", "white", "gray", "charcoal", "cream", "beige", "tan", "khaki", "brown"}

# Colors that pair well together (curated pairs beyond wheel logic)
CLASSIC_PAIRS = {
    frozenset({"navy", "white"}), frozenset({"navy", "cream"}), frozenset({"navy", "khaki"}),
    frozenset({"black", "white"}), frozenset({"charcoal", "white"}), frozenset({"gray", "blue"}),
    frozenset({"brown", "beige"}), frozenset({"brown", "cream"}), frozenset({"olive", "cream"}),
    frozenset({"navy", "brown"}), frozenset({"burgundy", "gray"}), frozenset({"teal", "cream"}),
    frozenset({"white", "blue"}), frozenset({"black", "red"}), frozenset({"gray", "pink"}),
    frozenset({"charcoal", "blue"}), frozenset({"navy", "gray"}), frozenset({"denim", "white"}),
}


def _color_harmony_score(colors: List[str]) -> float:
    """Score 0-1 for how well a set of colors work together."""
    if len(colors) <= 1:
        return 0.8

    unique = list(set(c.lower() for c in colors if c))
    if len(unique) <= 1:
        return 0.7  # monochrome — safe but not exciting

    neutrals = [c for c in unique if c in NEUTRAL_COLORS]
    chromatic = [c for c in unique if c not in NEUTRAL_COLORS]

    score = 0.5  # baseline

    # Reward neutral-heavy outfits (safe and elegant)
    if len(neutrals) >= len(unique) - 1:
        score += 0.3

    # Reward classic pairs
    for a, b in itertools.combinations(unique, 2):
        if frozenset({a, b}) in CLASSIC_PAIRS:
            score += 0.2

    # Penalize too many competing chromatic colors
    if len(chromatic) > 2:
        score -= 0.2 * (len(chromatic) - 2)

    # Complementary colors on the wheel get a small bonus
    for a, b in itertools.combinations(chromatic, 2):
        pa, pb = COLOR_WHEEL.get(a), COLOR_WHEEL.get(b)
        if pa is not None and pb is not None:
            diff = abs(pa - pb)
            if diff == 6:   # complementary
                score += 0.15
            elif diff <= 2: # analogous
                score += 0.1

    return max(0.0, min(1.0, score))


# ── Style compatibility ──────────────────────────────────────────────────────

STYLE_COMPAT = {
    "formal":       {"formal": 1.0, "smart_casual": 0.5, "casual": 0.1, "sport": 0.0, "streetwear": 0.0},
    "smart_casual":  {"formal": 0.5, "smart_casual": 1.0, "casual": 0.6, "sport": 0.1, "streetwear": 0.2},
    "casual":       {"formal": 0.1, "smart_casual": 0.6, "casual": 1.0, "sport": 0.4, "streetwear": 0.5},
    "sport":        {"formal": 0.0, "smart_casual": 0.1, "casual": 0.4, "sport": 1.0, "streetwear": 0.4},
    "streetwear":   {"formal": 0.0, "smart_casual": 0.2, "casual": 0.5, "sport": 0.4, "streetwear": 1.0},
}

OCCASION_STYLES = {
    "work":     ["formal", "smart_casual"],
    "casual":   ["casual", "smart_casual", "streetwear"],
    "event":    ["formal", "smart_casual"],
    "sport":    ["sport", "casual"],
    "date":     ["smart_casual", "casual"],
    "travel":   ["casual", "smart_casual"],
    "party":    ["streetwear", "smart_casual", "casual"],
}

# What constitutes a complete outfit per category
SLOT_MAP = {
    "top":       ["shirt", "dress"],
    "bottom":    ["pants", "skirt"],
    "outerwear": ["jacket", "suit"],
    "footwear":  ["shoes"],
    "accessory": ["accessory"],
}


def _classify_slot(clothing_type: str) -> str:
    for slot, types in SLOT_MAP.items():
        if clothing_type in types:
            return slot
    return "other"


# ── Pattern rules ─────────────────────────────────────────────────────────────

def _pattern_score(patterns: List[str]) -> float:
    non_plain = [p for p in patterns if p and p != "plain"]
    if len(non_plain) == 0:
        return 0.7  # all plain — safe
    if len(non_plain) == 1:
        return 0.9  # one pattern piece — stylish
    if len(non_plain) >= 2:
        if len(set(non_plain)) == 1:
            return 0.3  # matching patterns — risky
        return 0.2  # clashing patterns
    return 0.5


# ── Outfit generation ────────────────────────────────────────────────────────

def _group_by_slot(items: List[Dict]) -> Dict[str, List[Dict]]:
    groups = defaultdict(list)
    for item in items:
        slot = _classify_slot(item["clothing_type"])
        groups[slot].append(item)
    return groups


def _score_outfit(pieces: List[Dict], target_style: str) -> float:
    """Score an outfit from 0 to 1."""
    colors = [p.get("color_primary", "") for p in pieces]
    patterns = [p.get("pattern", "plain") for p in pieces]
    styles = [p.get("style", "casual") for p in pieces]

    color_score = _color_harmony_score(colors)
    pattern_sc = _pattern_score(patterns)

    # Style consistency
    style_scores = []
    for s in styles:
        compat = STYLE_COMPAT.get(target_style, {}).get(s, 0.3)
        style_scores.append(compat)
    style_sc = sum(style_scores) / len(style_scores) if style_scores else 0.5

    # Weighted final score
    return round(color_score * 0.4 + style_sc * 0.4 + pattern_sc * 0.2, 3)


def generate_outfits(
    wardrobe: List[Dict],
    style_mode: str = "casual",
    occasion: Optional[str] = None,
    weather: Optional[str] = None,
    max_results: int = 5,
    favorite_colors: Optional[List[str]] = None,
    avoided_colors: Optional[List[str]] = None,
) -> List[Dict[str, Any]]:
    """
    Generate and rank outfit combinations from the user's wardrobe.

    Returns list of {items: [...], score: float, notes: str}
    """
    # 1. Filter by occasion-appropriate styles
    allowed_styles = OCCASION_STYLES.get(occasion, []) if occasion else []

    filtered = wardrobe
    if avoided_colors:
        ac = {c.lower() for c in avoided_colors}
        filtered = [i for i in filtered if i.get("color_primary", "").lower() not in ac]

    # 2. Group by slot
    groups = _group_by_slot(filtered)

    tops = groups.get("top", [])
    bottoms = groups.get("bottom", [])
    footwear = groups.get("footwear", [])
    outerwear = groups.get("outerwear", [])
    accessories = groups.get("accessory", [])

    # Dresses are self-contained tops
    dresses = [t for t in tops if t.get("clothing_type") == "dress"]
    shirts = [t for t in tops if t.get("clothing_type") != "dress"]

    if not tops and not dresses:
        return []

    # 3. Generate candidate combos
    candidates = []

    # Shirt + bottom + shoes
    for top, bottom in itertools.product(shirts[:15], bottoms[:15]):
        shoes_pick = footwear[:10] if footwear else [None]
        for shoe in shoes_pick:
            pieces = [p for p in [top, bottom, shoe] if p]
            candidates.append(pieces)

    # Dress + shoes
    for dress in dresses[:10]:
        shoes_pick = footwear[:10] if footwear else [None]
        for shoe in shoes_pick:
            pieces = [p for p in [dress, shoe] if p]
            candidates.append(pieces)

    if not candidates:
        return []

    # 4. Score and sort
    scored = []
    for pieces in candidates:
        score = _score_outfit(pieces, style_mode)

        # Bonus for favorite colors
        if favorite_colors:
            fc = {c.lower() for c in favorite_colors}
            fav_count = sum(1 for p in pieces if p.get("color_primary", "").lower() in fc)
            score += fav_count * 0.05

        score = min(1.0, score)
        scored.append((score, pieces))

    scored.sort(key=lambda x: x[0], reverse=True)

    # 5. Optionally add accessories / outerwear to top outfits
    results = []
    for score, pieces in scored[:max_results]:
        outfit = {
            "items": pieces,
            "score": round(score, 3),
        }

        # Add jacket suggestion for cold weather or formal
        if weather in ("cold", "cool") and outerwear:
            jacket = random.choice(outerwear)
            outfit["items"].append(jacket)
            outfit["notes"] = f"Added {jacket.get('sub_type', 'jacket')} for {weather} weather"
        elif style_mode == "formal" and outerwear:
            formal_ow = [o for o in outerwear if o.get("style") in ("formal", "smart_casual")]
            if formal_ow:
                outfit["items"].append(formal_ow[0])

        # Suggest an accessory
        if accessories and random.random() > 0.4:
            outfit["accessory_suggestion"] = random.choice(accessories)

        results.append(outfit)

    return results


# ── Missing items detection ──────────────────────────────────────────────────

WARDROBE_ESSENTIALS = {
    "casual": {
        "shirt": ["t-shirt", "polo", "henley"],
        "pants": ["jeans", "chinos"],
        "shoes": ["sneakers", "casual shoes"],
        "jacket": ["hoodie", "light jacket"],
    },
    "formal": {
        "shirt": ["dress shirt"],
        "pants": ["dress pants", "trousers"],
        "shoes": ["oxford", "loafer", "dress shoes"],
        "jacket": ["blazer", "suit jacket"],
        "accessory": ["tie", "belt", "watch"],
    },
    "sport": {
        "shirt": ["athletic top", "tank top"],
        "pants": ["joggers", "shorts", "athletic shorts"],
        "shoes": ["running shoes", "trainers"],
        "jacket": ["windbreaker"],
    },
    "smart_casual": {
        "shirt": ["button-down shirt", "polo"],
        "pants": ["chinos", "dark jeans"],
        "shoes": ["loafer", "clean sneakers"],
        "jacket": ["blazer", "cardigan"],
    },
    "streetwear": {
        "shirt": ["graphic tee", "oversized tee"],
        "pants": ["cargo pants", "joggers"],
        "shoes": ["sneakers", "high-tops"],
        "jacket": ["hoodie", "bomber jacket"],
        "accessory": ["cap", "chain"],
    },
}

ESSENTIAL_COLORS = ["black", "white", "navy", "gray"]


def detect_missing_items(
    wardrobe: List[Dict],
    style_mode: str = "casual",
) -> List[Dict[str, Any]]:
    """Analyze wardrobe and suggest missing essential items."""
    groups = _group_by_slot(wardrobe)
    essentials = WARDROBE_ESSENTIALS.get(style_mode, WARDROBE_ESSENTIALS["casual"])
    suggestions = []

    # Check each essential category
    for slot, needed_subtypes in essentials.items():
        mapped_slot = _classify_slot(slot)
        owned = groups.get(mapped_slot, [])

        if not owned:
            suggestions.append({
                "priority": "high",
                "category": slot,
                "suggestion": f"You have no {slot}s — consider getting: {', '.join(needed_subtypes)}",
                "recommended_items": needed_subtypes,
            })
        else:
            owned_subs = {(i.get("sub_type") or "").lower() for i in owned}
            missing = [s for s in needed_subtypes if s.lower() not in owned_subs]
            if missing:
                suggestions.append({
                    "priority": "medium",
                    "category": slot,
                    "suggestion": f"Consider adding: {', '.join(missing)}",
                    "recommended_items": missing,
                })

    # Check color diversity
    owned_colors = {i.get("color_primary", "").lower() for i in wardrobe}
    missing_colors = [c for c in ESSENTIAL_COLORS if c not in owned_colors]
    if missing_colors:
        suggestions.append({
            "priority": "low",
            "category": "colors",
            "suggestion": f"Your wardrobe is missing versatile colors: {', '.join(missing_colors)}",
            "recommended_items": [f"Any {c} basic" for c in missing_colors],
        })

    # Check ratio imbalance
    top_count = len(groups.get("top", []))
    bottom_count = len(groups.get("bottom", []))
    if top_count > 0 and bottom_count > 0:
        ratio = top_count / bottom_count
        if ratio > 3:
            suggestions.append({
                "priority": "high",
                "category": "pants",
                "suggestion": f"You have {top_count} tops but only {bottom_count} bottoms — add more pants/skirts",
                "recommended_items": essentials.get("pants", ["versatile pants"]),
            })
        elif ratio < 0.5:
            suggestions.append({
                "priority": "high",
                "category": "shirt",
                "suggestion": f"You have {bottom_count} bottoms but only {top_count} tops — add more shirts",
                "recommended_items": essentials.get("shirt", ["versatile shirt"]),
            })

    return suggestions
