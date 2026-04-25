"""
shopping.py — API endpoints for smart shopping assistant.
"""

from typing import Optional

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from ..modules.database import get_db, ClothingItem, UserPreference
from ..modules.outfit_engine import detect_missing_items
from ..modules.shopping_agent import search_products, get_shopping_suggestions

import json

router = APIRouter(prefix="/api/shopping", tags=["Shopping"])


@router.get("/search")
async def search_shop(
    query: str = Query(..., description="What to search for, e.g. 'navy blazer'"),
    style: str = Query("casual"),
    budget_min: float = Query(0),
    budget_max: float = Query(200),
    limit: int = Query(8, ge=1, le=20),
):
    """Search for clothing items to buy."""
    return await search_products(
        query=query,
        style=style,
        budget_min=budget_min,
        budget_max=budget_max,
        limit=limit,
    )


@router.get("/suggestions")
async def smart_suggestions(
    style_mode: str = Query("casual"),
    budget_min: float = Query(0),
    budget_max: float = Query(200),
    user_id: str = Query("default"),
    db: Session = Depends(get_db),
):
    """
    Analyze wardrobe gaps and suggest products to buy.
    Combines missing-items detection with shopping search.
    """
    items = db.query(ClothingItem).filter(ClothingItem.user_id == user_id).all()
    wardrobe = [i.to_dict() for i in items]

    # Get user budget prefs
    pref = db.query(UserPreference).filter(UserPreference.user_id == user_id).first()
    if pref:
        budget_min = pref.budget_min or budget_min
        budget_max = pref.budget_max or budget_max

    missing = detect_missing_items(wardrobe, style_mode)

    if not missing:
        return {
            "message": "Your wardrobe looks well-rounded!",
            "suggestions": [],
        }

    results = await get_shopping_suggestions(missing, budget_min, budget_max)

    return {
        "wardrobe_gaps": missing,
        "shopping_suggestions": results,
        "budget_range": {"min": budget_min, "max": budget_max},
    }
