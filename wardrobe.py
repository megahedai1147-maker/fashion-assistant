"""
wardrobe.py — API endpoints for wardrobe management.
"""

import os
import json
import uuid
from typing import Optional

from fastapi import APIRouter, Depends, UploadFile, File, Form, HTTPException
from sqlalchemy.orm import Session

from ..modules.database import get_db, ClothingItem
from ..modules.image_processor import analyze_clothing_image

router = APIRouter(prefix="/api/wardrobe", tags=["Wardrobe"])

UPLOAD_DIR = os.getenv("UPLOAD_DIR", "data/uploads")
os.makedirs(UPLOAD_DIR, exist_ok=True)


@router.post("/upload")
async def upload_clothing(
    file: UploadFile = File(...),
    user_id: str = Form("default"),
    name: Optional[str] = Form(None),
    brand: Optional[str] = Form(None),
    # Allow manual overrides
    clothing_type: Optional[str] = Form(None),
    color: Optional[str] = Form(None),
    style: Optional[str] = Form(None),
    db: Session = Depends(get_db),
):
    """Upload a clothing image for analysis and storage."""
    # Read & save image
    contents = await file.read()
    ext = file.filename.rsplit(".", 1)[-1] if "." in file.filename else "jpg"
    filename = f"{uuid.uuid4().hex}.{ext}"
    filepath = os.path.join(UPLOAD_DIR, filename)

    with open(filepath, "wb") as f:
        f.write(contents)

    # Analyze image
    analysis = await analyze_clothing_image(contents, file.filename)

    # Apply manual overrides
    if clothing_type:
        analysis["clothing_type"] = clothing_type
    if color:
        analysis["color_primary"] = color
    if style:
        analysis["style"] = style

    # Store in DB
    item = ClothingItem(
        user_id=user_id,
        image_path=f"/uploads/{filename}",
        clothing_type=analysis.get("clothing_type", "shirt"),
        sub_type=analysis.get("sub_type"),
        color_primary=analysis.get("color_primary", "unknown"),
        color_secondary=analysis.get("color_secondary"),
        style=analysis.get("style", "casual"),
        pattern=analysis.get("pattern", "plain"),
        season=analysis.get("season", "all"),
        fabric=analysis.get("fabric"),
        brand=brand,
        name=name or f"{analysis.get('color_primary', '')} {analysis.get('sub_type') or analysis.get('clothing_type', '')}".strip(),
    )
    db.add(item)
    db.commit()
    db.refresh(item)

    return {
        "message": "Clothing item added successfully",
        "item": item.to_dict(),
        "analysis": analysis,
    }


@router.post("/add")
async def add_clothing_manually(
    clothing_type: str = Form(...),
    color_primary: str = Form(...),
    style: str = Form("casual"),
    sub_type: Optional[str] = Form(None),
    pattern: Optional[str] = Form("plain"),
    season: Optional[str] = Form("all"),
    fabric: Optional[str] = Form(None),
    name: Optional[str] = Form(None),
    brand: Optional[str] = Form(None),
    user_id: str = Form("default"),
    db: Session = Depends(get_db),
):
    """Add a clothing item manually without an image."""
    item = ClothingItem(
        user_id=user_id,
        clothing_type=clothing_type,
        sub_type=sub_type,
        color_primary=color_primary,
        style=style,
        pattern=pattern or "plain",
        season=season or "all",
        fabric=fabric,
        brand=brand,
        name=name or f"{color_primary} {sub_type or clothing_type}",
    )
    db.add(item)
    db.commit()
    db.refresh(item)

    return {"message": "Item added", "item": item.to_dict()}


@router.get("/")
async def list_wardrobe(
    user_id: str = "default",
    clothing_type: Optional[str] = None,
    style: Optional[str] = None,
    db: Session = Depends(get_db),
):
    """List all clothing items in the wardrobe."""
    query = db.query(ClothingItem).filter(ClothingItem.user_id == user_id)

    if clothing_type:
        query = query.filter(ClothingItem.clothing_type == clothing_type)
    if style:
        query = query.filter(ClothingItem.style == style)

    items = query.order_by(ClothingItem.created_at.desc()).all()
    return {"items": [i.to_dict() for i in items], "total": len(items)}


@router.get("/{item_id}")
async def get_item(item_id: int, db: Session = Depends(get_db)):
    """Get a specific clothing item."""
    item = db.query(ClothingItem).filter(ClothingItem.id == item_id).first()
    if not item:
        raise HTTPException(status_code=404, detail="Item not found")
    return item.to_dict()


@router.delete("/{item_id}")
async def delete_item(item_id: int, db: Session = Depends(get_db)):
    """Delete a clothing item."""
    item = db.query(ClothingItem).filter(ClothingItem.id == item_id).first()
    if not item:
        raise HTTPException(status_code=404, detail="Item not found")

    # Delete image file if exists
    if item.image_path:
        full = os.path.join("data", item.image_path.lstrip("/"))
        if os.path.exists(full):
            os.remove(full)

    db.delete(item)
    db.commit()
    return {"message": "Item deleted", "id": item_id}


@router.patch("/{item_id}/favorite")
async def toggle_favorite(item_id: int, db: Session = Depends(get_db)):
    """Toggle favorite status."""
    item = db.query(ClothingItem).filter(ClothingItem.id == item_id).first()
    if not item:
        raise HTTPException(status_code=404, detail="Item not found")

    item.is_favorite = not item.is_favorite
    db.commit()
    return {"id": item_id, "is_favorite": item.is_favorite}
