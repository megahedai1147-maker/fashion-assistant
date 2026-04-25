"""
main.py — FastAPI application entry point.
"""

import os
import json
import logging

from fastapi import FastAPI, Request
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse

from app.modules.database import init_db, SessionLocal, ClothingItem, UserPreference
from app.routers import wardrobe, outfits, shopping

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(
    title="Smart Fashion Assistant",
    description="AI-powered personal fashion assistant — wardrobe management, outfit generation, and smart shopping.",
    version="1.0.0",
)

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# Mount routers
app.include_router(wardrobe.router)
app.include_router(outfits.router)
app.include_router(shopping.router)

# Serve uploaded images
UPLOAD_DIR = os.getenv("UPLOAD_DIR", "data/uploads")
os.makedirs(UPLOAD_DIR, exist_ok=True)
app.mount("/uploads", StaticFiles(directory=UPLOAD_DIR), name="uploads")


# ── Seed demo data ───────────────────────────────────────────────────────────

DEMO_WARDROBE = [
    # Tops
    {"clothing_type": "shirt", "sub_type": "t-shirt", "color_primary": "white", "style": "casual", "pattern": "plain", "season": "all", "fabric": "cotton", "name": "White Classic Tee"},
    {"clothing_type": "shirt", "sub_type": "t-shirt", "color_primary": "black", "style": "casual", "pattern": "plain", "season": "all", "fabric": "cotton", "name": "Black Essential Tee"},
    {"clothing_type": "shirt", "sub_type": "dress shirt", "color_primary": "blue", "style": "formal", "pattern": "plain", "season": "all", "fabric": "cotton", "name": "Blue Dress Shirt"},
    {"clothing_type": "shirt", "sub_type": "polo", "color_primary": "navy", "style": "smart_casual", "pattern": "plain", "season": "summer", "fabric": "cotton", "name": "Navy Polo"},
    {"clothing_type": "shirt", "sub_type": "henley", "color_primary": "gray", "style": "casual", "pattern": "plain", "season": "fall", "fabric": "cotton", "name": "Gray Henley"},
    {"clothing_type": "shirt", "sub_type": "dress shirt", "color_primary": "white", "style": "formal", "pattern": "plain", "season": "all", "fabric": "cotton", "name": "White Formal Shirt"},
    {"clothing_type": "shirt", "sub_type": "graphic tee", "color_primary": "charcoal", "style": "streetwear", "pattern": "printed", "season": "all", "fabric": "cotton", "name": "Graphic Band Tee"},
    # Bottoms
    {"clothing_type": "pants", "sub_type": "jeans", "color_primary": "denim", "style": "casual", "pattern": "plain", "season": "all", "fabric": "denim", "name": "Classic Blue Jeans"},
    {"clothing_type": "pants", "sub_type": "chinos", "color_primary": "khaki", "style": "smart_casual", "pattern": "plain", "season": "all", "fabric": "cotton", "name": "Khaki Chinos"},
    {"clothing_type": "pants", "sub_type": "dress pants", "color_primary": "charcoal", "style": "formal", "pattern": "plain", "season": "all", "fabric": "wool", "name": "Charcoal Dress Pants"},
    {"clothing_type": "pants", "sub_type": "joggers", "color_primary": "black", "style": "sport", "pattern": "plain", "season": "all", "fabric": "polyester", "name": "Black Joggers"},
    {"clothing_type": "pants", "sub_type": "shorts", "color_primary": "navy", "style": "casual", "pattern": "plain", "season": "summer", "fabric": "cotton", "name": "Navy Chino Shorts"},
    # Outerwear
    {"clothing_type": "jacket", "sub_type": "blazer", "color_primary": "navy", "style": "formal", "pattern": "plain", "season": "all", "fabric": "wool", "name": "Navy Blazer"},
    {"clothing_type": "jacket", "sub_type": "hoodie", "color_primary": "gray", "style": "casual", "pattern": "plain", "season": "fall", "fabric": "cotton", "name": "Gray Zip Hoodie"},
    {"clothing_type": "jacket", "sub_type": "bomber jacket", "color_primary": "olive", "style": "streetwear", "pattern": "plain", "season": "fall", "fabric": "polyester", "name": "Olive Bomber Jacket"},
    # Shoes
    {"clothing_type": "shoes", "sub_type": "sneakers", "color_primary": "white", "style": "casual", "pattern": "plain", "season": "all", "fabric": "leather", "name": "White Leather Sneakers"},
    {"clothing_type": "shoes", "sub_type": "oxford", "color_primary": "brown", "style": "formal", "pattern": "plain", "season": "all", "fabric": "leather", "name": "Brown Oxford Shoes"},
    {"clothing_type": "shoes", "sub_type": "running shoes", "color_primary": "black", "style": "sport", "pattern": "plain", "season": "all", "fabric": "synthetic", "name": "Black Running Shoes"},
    {"clothing_type": "shoes", "sub_type": "loafer", "color_primary": "tan", "style": "smart_casual", "pattern": "plain", "season": "all", "fabric": "leather", "name": "Tan Leather Loafers"},
    # Accessories
    {"clothing_type": "accessory", "sub_type": "watch", "color_primary": "black", "style": "formal", "pattern": "plain", "season": "all", "name": "Black Chronograph Watch"},
    {"clothing_type": "accessory", "sub_type": "belt", "color_primary": "brown", "style": "smart_casual", "pattern": "plain", "season": "all", "fabric": "leather", "name": "Brown Leather Belt"},
    {"clothing_type": "accessory", "sub_type": "scarf", "color_primary": "burgundy", "style": "smart_casual", "pattern": "plain", "season": "winter", "fabric": "wool", "name": "Burgundy Wool Scarf"},
]


def seed_demo_data():
    """Populate database with demo wardrobe items if empty."""
    db = SessionLocal()
    try:
        count = db.query(ClothingItem).count()
        if count > 0:
            logger.info("Database already has %d items, skipping seed.", count)
            return

        for data in DEMO_WARDROBE:
            item = ClothingItem(user_id="default", **data)
            db.add(item)

        # Default preferences
        pref = UserPreference(
            user_id="default",
            favorite_colors=json.dumps(["navy", "white", "black"]),
            preferred_styles=json.dumps(["casual", "smart_casual"]),
            default_style_mode="casual",
            budget_min=20,
            budget_max=150,
        )
        db.add(pref)
        db.commit()
        logger.info("Seeded %d demo wardrobe items.", len(DEMO_WARDROBE))
    finally:
        db.close()


# ── Startup ──────────────────────────────────────────────────────────────────

@app.on_event("startup")
async def startup():
    init_db()
    seed_demo_data()
    logger.info("Fashion Assistant API ready!")


# ── Health check ──────────────────────────────────────────────────────────────

@app.get("/api/health")
async def health():
    return {"status": "ok", "service": "Smart Fashion Assistant"}
