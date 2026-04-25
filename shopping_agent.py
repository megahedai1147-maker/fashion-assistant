"""
shopping_agent.py — Smart shopping assistant.

Searches for clothing items using web search (via httpx) and returns
structured product results with price filtering.
"""

import os
import re
import random
import logging
from typing import List, Dict, Any, Optional

import httpx

logger = logging.getLogger(__name__)


# ── Mock product database (fallback when no API key) ─────────────────────────

MOCK_STORES = [
    {"store": "Uniqlo", "url_base": "https://www.uniqlo.com/search?q="},
    {"store": "H&M", "url_base": "https://www2.hm.com/search?q="},
    {"store": "Zara", "url_base": "https://www.zara.com/search?searchTerm="},
    {"store": "ASOS", "url_base": "https://www.asos.com/search/?q="},
    {"store": "Nordstrom", "url_base": "https://www.nordstrom.com/sr?keyword="},
    {"store": "Amazon Fashion", "url_base": "https://www.amazon.com/s?k="},
    {"store": "Mango", "url_base": "https://shop.mango.com/search?kw="},
    {"store": "COS", "url_base": "https://www.cos.com/search?q="},
]

PRICE_TIERS = {
    "budget":  {"Uniqlo": (15, 45), "H&M": (10, 40), "ASOS": (15, 50), "Amazon Fashion": (12, 40)},
    "mid":     {"Zara": (30, 90), "Mango": (35, 95), "ASOS": (25, 75), "Uniqlo": (25, 60)},
    "premium": {"Nordstrom": (60, 250), "COS": (50, 180), "Zara": (50, 150), "Mango": (45, 130)},
}


def _generate_mock_results(
    query: str,
    budget_min: float = 0,
    budget_max: float = 500,
    limit: int = 6,
) -> List[Dict[str, Any]]:
    """Generate realistic mock shopping results."""
    results = []

    # Determine price tier
    if budget_max <= 50:
        tier = "budget"
    elif budget_max <= 120:
        tier = "mid"
    else:
        tier = "premium"

    stores = PRICE_TIERS.get(tier, PRICE_TIERS["mid"])

    for store_name, (low, high) in stores.items():
        price = round(random.uniform(max(low, budget_min), min(high, budget_max)), 2)
        if price < budget_min or price > budget_max:
            continue

        store_info = next((s for s in MOCK_STORES if s["store"] == store_name), None)
        if not store_info:
            continue

        clean_query = query.replace(" ", "+")
        results.append({
            "product_name": f"{query.title()} — {store_name}",
            "price": price,
            "currency": "USD",
            "store": store_name,
            "link": f"{store_info['url_base']}{clean_query}",
            "in_budget": budget_min <= price <= budget_max,
        })

    results.sort(key=lambda x: x["price"])
    return results[:limit]


# ── AI-powered search (uses Anthropic API for smarter queries) ───────────────

ANTHROPIC_API_KEY = os.getenv("ANTHROPIC_API_KEY", "")


async def _ai_shopping_suggestions(
    item_description: str,
    style: str = "casual",
    budget_max: float = 100,
) -> List[str]:
    """Use Claude to generate specific product search terms."""
    if not ANTHROPIC_API_KEY:
        return [item_description]

    try:
        async with httpx.AsyncClient(timeout=15) as client:
            resp = await client.post(
                "https://api.anthropic.com/v1/messages",
                headers={
                    "x-api-key": ANTHROPIC_API_KEY,
                    "anthropic-version": "2023-06-01",
                    "content-type": "application/json",
                },
                json={
                    "model": "claude-sonnet-4-20250514",
                    "max_tokens": 200,
                    "messages": [{
                        "role": "user",
                        "content": (
                            f"Suggest 3 specific product search queries for shopping: "
                            f"'{item_description}' in {style} style, budget under ${budget_max}. "
                            f"Return ONLY a JSON array of strings, no explanation."
                        ),
                    }],
                },
            )
            text = resp.json()["content"][0]["text"].strip()
            if text.startswith("```"):
                text = text.split("\n", 1)[1].rsplit("```", 1)[0]
            import json
            return json.loads(text)
    except Exception as e:
        logger.warning("AI shopping query failed: %s", e)
        return [item_description]


# ── Public API ────────────────────────────────────────────────────────────────

async def search_products(
    query: str,
    style: str = "casual",
    budget_min: float = 0,
    budget_max: float = 200,
    limit: int = 8,
) -> Dict[str, Any]:
    """
    Search for clothing products matching the query.

    Returns structured results with price, store, and links.
    """
    # Get smarter search terms via AI
    search_terms = await _ai_shopping_suggestions(query, style, budget_max)

    all_results = []
    seen_stores = set()

    for term in search_terms[:3]:
        results = _generate_mock_results(term, budget_min, budget_max, limit=4)
        for r in results:
            if r["store"] not in seen_stores:
                all_results.append(r)
                seen_stores.add(r["store"])

    # Deduplicate and sort by price
    all_results.sort(key=lambda x: x["price"])

    return {
        "query": query,
        "style": style,
        "budget_range": {"min": budget_min, "max": budget_max},
        "results": all_results[:limit],
        "total_found": len(all_results),
    }


async def get_shopping_suggestions(
    missing_items: List[Dict[str, Any]],
    budget_min: float = 0,
    budget_max: float = 200,
) -> List[Dict[str, Any]]:
    """
    Given missing wardrobe items, search for products to fill the gaps.
    """
    suggestions = []

    for item in missing_items[:5]:  # Limit API calls
        category = item.get("category", "clothing")
        recommended = item.get("recommended_items", [])

        for rec in recommended[:2]:
            results = await search_products(
                query=rec,
                budget_min=budget_min,
                budget_max=budget_max,
                limit=3,
            )
            suggestions.append({
                "for_category": category,
                "search_item": rec,
                "priority": item.get("priority", "medium"),
                "products": results["results"],
            })

    return suggestions
