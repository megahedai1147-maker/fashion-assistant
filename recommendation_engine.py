"""
recommendation_engine.py — Personalization layer.

Tracks user preferences from feedback and generates daily outfit suggestions.
"""

import json
import random
import datetime
from typing import List, Dict, Any, Optional
from collections import Counter

from sqlalchemy.orm import Session

from .database import ClothingItem, OutfitLog, UserPreference
from .outfit_engine import generate_outfits, detect_missing_items


# ── Preference learning ──────────────────────────────────────────────────────

def learn_preferences(db: Session, user_id: str = "default") -> Dict[str, Any]:
    """
    Analyze outfit feedback history to derive user preferences.
    Returns inferred favorite colors, styles, and avoided items.
    """
    liked_logs = db.query(OutfitLog).filter(
        OutfitLog.user_id == user_id,
        OutfitLog.feedback == "liked",
    ).all()

    disliked_logs = db.query(OutfitLog).filter(
        OutfitLog.user_id == user_id,
        OutfitLog.feedback == "disliked",
    ).all()

    # Gather item IDs from liked outfits
    liked_item_ids = []
    for log in liked_logs:
        liked_item_ids.extend(json.loads(log.item_ids or "[]"))

    disliked_item_ids = []
    for log in disliked_logs:
        disliked_item_ids.extend(json.loads(log.item_ids or "[]"))

    # Fetch actual items
    liked_items = db.query(ClothingItem).filter(ClothingItem.id.in_(liked_item_ids)).all() if liked_item_ids else []
    disliked_items = db.query(ClothingItem).filter(ClothingItem.id.in_(disliked_item_ids)).all() if disliked_item_ids else []

    # Count patterns
    liked_colors = Counter(i.color_primary for i in liked_items if i.color_primary)
    liked_styles = Counter(i.style for i in liked_items if i.style)
    disliked_colors = Counter(i.color_primary for i in disliked_items if i.color_primary)

    # Top preferences
    fav_colors = [c for c, _ in liked_colors.most_common(5)]
    pref_styles = [s for s, _ in liked_styles.most_common(3)]
    avoid_colors = [c for c, count in disliked_colors.most_common(3)
                    if count >= 2 and c not in fav_colors]

    return {
        "favorite_colors": fav_colors,
        "preferred_styles": pref_styles,
        "avoided_colors": avoid_colors,
        "liked_count": len(liked_logs),
        "disliked_count": len(disliked_logs),
    }


def update_stored_preferences(db: Session, user_id: str = "default"):
    """Learn from feedback and update the user_preferences record."""
    learned = learn_preferences(db, user_id)

    pref = db.query(UserPreference).filter(UserPreference.user_id == user_id).first()
    if not pref:
        pref = UserPreference(user_id=user_id)
        db.add(pref)

    if learned["favorite_colors"]:
        pref.favorite_colors = json.dumps(learned["favorite_colors"])
    if learned["preferred_styles"]:
        pref.preferred_styles = json.dumps(learned["preferred_styles"])
    if learned["avoided_colors"]:
        pref.avoided_colors = json.dumps(learned["avoided_colors"])

    db.commit()
    return pref.to_dict()


# ── Daily outfit ──────────────────────────────────────────────────────────────

def get_daily_outfit(
    db: Session,
    user_id: str = "default",
    style_mode: Optional[str] = None,
    occasion: str = "casual",
    weather: Optional[str] = None,
) -> Dict[str, Any]:
    """
    Generate a daily outfit suggestion, avoiding recently worn combinations.
    """
    # Fetch wardrobe
    items = db.query(ClothingItem).filter(ClothingItem.user_id == user_id).all()
    if not items:
        return {"error": "Wardrobe is empty. Upload some clothing items first!"}

    wardrobe = [i.to_dict() for i in items]

    # Fetch preferences
    pref = db.query(UserPreference).filter(UserPreference.user_id == user_id).first()
    fav_colors = json.loads(pref.favorite_colors) if pref and pref.favorite_colors else []
    avoided = json.loads(pref.avoided_colors) if pref and pref.avoided_colors else []
    mode = style_mode or (pref.default_style_mode if pref else "casual")

    # Get recent outfit IDs to avoid repeats
    week_ago = datetime.datetime.utcnow() - datetime.timedelta(days=7)
    recent_logs = db.query(OutfitLog).filter(
        OutfitLog.user_id == user_id,
        OutfitLog.created_at >= week_ago,
    ).all()
    recent_item_sets = [frozenset(json.loads(l.item_ids or "[]")) for l in recent_logs]

    # Generate candidates
    outfits = generate_outfits(
        wardrobe,
        style_mode=mode,
        occasion=occasion,
        weather=weather,
        max_results=10,
        favorite_colors=fav_colors,
        avoided_colors=avoided,
    )

    # Filter out recently worn combos
    fresh_outfits = []
    for outfit in outfits:
        ids = frozenset(i["id"] for i in outfit["items"])
        if ids not in recent_item_sets:
            fresh_outfits.append(outfit)

    if fresh_outfits:
        # Pick the highest-scored fresh outfit, with slight randomness
        top = fresh_outfits[:3]
        chosen = random.choice(top)
    elif outfits:
        chosen = outfits[0]  # fallback to best even if recent
    else:
        return {"error": "Not enough items to create an outfit."}

    return {
        "outfit": chosen,
        "style_mode": mode,
        "occasion": occasion,
        "weather": weather,
        "date": str(datetime.date.today()),
    }


# ── Wardrobe analytics ───────────────────────────────────────────────────────

def wardrobe_analytics(db: Session, user_id: str = "default") -> Dict[str, Any]:
    """Return stats about the user's wardrobe."""
    items = db.query(ClothingItem).filter(ClothingItem.user_id == user_id).all()

    if not items:
        return {"total_items": 0}

    type_counts = Counter(i.clothing_type for i in items)
    color_counts = Counter(i.color_primary for i in items)
    style_counts = Counter(i.style for i in items)

    return {
        "total_items": len(items),
        "by_type": dict(type_counts),
        "by_color": dict(color_counts),
        "by_style": dict(style_counts),
        "favorites": sum(1 for i in items if i.is_favorite),
    }
