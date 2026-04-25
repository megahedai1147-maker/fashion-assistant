"""
outfits.py — API endpoints for outfit generation and recommendations.
"""

import json
from typing import Optional

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from ..modules.database import get_db, ClothingItem, OutfitLog, UserPreference
from ..modules.outfit_engine import generate_outfits, detect_missing_items
from ..modules.recommendation_engine import (
    get_daily_outfit,
    learn_preferences,
    update_stored_preferences,
    wardrobe_analytics,
)

router = APIRouter(prefix="/api/outfits", tags=["Outfits"])


@router.get("/generate")
async def generate_outfit_suggestions(
    style_mode: str = Query("casual", description="Style mode: casual, formal, smart_casual, sport, streetwear"),
    occasion: Optional[str] = Query(None, description="Occasion: work, casual, event, sport, date, travel, party"),
    weather: Optional[str] = Query(None, description="Weather: hot, warm, cool, cold"),
    max_results: int = Query(5, ge=1, le=20),
    user_id: str = Query("default"),
    db: Session = Depends(get_db),
):
    """Generate outfit combinations from the wardrobe."""
    items = db.query(ClothingItem).filter(ClothingItem.user_id == user_id).all()
    if not items:
        return {"outfits": [], "message": "Wardrobe is empty"}

    wardrobe = [i.to_dict() for i in items]

    # Fetch user preferences
    pref = db.query(UserPreference).filter(UserPreference.user_id == user_id).first()
    fav_colors = json.loads(pref.favorite_colors) if pref else []
    avoided = json.loads(pref.avoided_colors) if pref else []

    outfits = generate_outfits(
        wardrobe,
        style_mode=style_mode,
        occasion=occasion,
        weather=weather,
        max_results=max_results,
        favorite_colors=fav_colors,
        avoided_colors=avoided,
    )

    return {
        "outfits": outfits,
        "count": len(outfits),
        "style_mode": style_mode,
        "occasion": occasion,
    }


@router.get("/daily")
async def daily_outfit(
    style_mode: Optional[str] = None,
    occasion: str = "casual",
    weather: Optional[str] = None,
    user_id: str = "default",
    db: Session = Depends(get_db),
):
    """Get today's outfit suggestion."""
    return get_daily_outfit(db, user_id, style_mode, occasion, weather)


@router.post("/feedback")
async def submit_feedback(
    item_ids: str = Query(..., description="Comma-separated clothing item IDs"),
    feedback: str = Query(..., description="liked, disliked, or neutral"),
    occasion: Optional[str] = None,
    style_mode: Optional[str] = None,
    user_id: str = "default",
    db: Session = Depends(get_db),
):
    """Submit feedback on an outfit to improve future recommendations."""
    ids = [int(x.strip()) for x in item_ids.split(",") if x.strip().isdigit()]

    log = OutfitLog(
        user_id=user_id,
        item_ids=json.dumps(ids),
        occasion=occasion or "casual",
        style_mode=style_mode or "casual",
        feedback=feedback,
        score=1.0 if feedback == "liked" else (0.0 if feedback == "disliked" else 0.5),
    )
    db.add(log)
    db.commit()

    # Update learned preferences
    updated_prefs = update_stored_preferences(db, user_id)

    return {
        "message": f"Feedback '{feedback}' recorded",
        "updated_preferences": updated_prefs,
    }


@router.get("/missing")
async def get_missing_items(
    style_mode: str = "casual",
    user_id: str = "default",
    db: Session = Depends(get_db),
):
    """Detect missing essential items in the wardrobe."""
    items = db.query(ClothingItem).filter(ClothingItem.user_id == user_id).all()
    wardrobe = [i.to_dict() for i in items]
    missing = detect_missing_items(wardrobe, style_mode)
    return {"missing_items": missing, "style_mode": style_mode}


@router.get("/analytics")
async def get_analytics(
    user_id: str = "default",
    db: Session = Depends(get_db),
):
    """Get wardrobe analytics and stats."""
    return wardrobe_analytics(db, user_id)


@router.get("/preferences")
async def get_preferences(
    user_id: str = "default",
    db: Session = Depends(get_db),
):
    """Get user's learned and stored preferences."""
    pref = db.query(UserPreference).filter(UserPreference.user_id == user_id).first()
    stored = pref.to_dict() if pref else {}
    learned = learn_preferences(db, user_id)
    return {"stored": stored, "learned": learned}


@router.put("/preferences")
async def set_preferences(
    default_style_mode: Optional[str] = None,
    favorite_colors: Optional[str] = None,
    avoided_colors: Optional[str] = None,
    budget_min: Optional[float] = None,
    budget_max: Optional[float] = None,
    user_id: str = "default",
    db: Session = Depends(get_db),
):
    """Manually set user preferences."""
    pref = db.query(UserPreference).filter(UserPreference.user_id == user_id).first()
    if not pref:
        pref = UserPreference(user_id=user_id)
        db.add(pref)

    if default_style_mode:
        pref.default_style_mode = default_style_mode
    if favorite_colors:
        pref.favorite_colors = json.dumps([c.strip() for c in favorite_colors.split(",")])
    if avoided_colors:
        pref.avoided_colors = json.dumps([c.strip() for c in avoided_colors.split(",")])
    if budget_min is not None:
        pref.budget_min = budget_min
    if budget_max is not None:
        pref.budget_max = budget_max

    db.commit()
    return {"message": "Preferences updated", "preferences": pref.to_dict()}
