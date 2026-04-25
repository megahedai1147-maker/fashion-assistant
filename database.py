"""
database.py — SQLite database layer using SQLAlchemy async.
Tables: clothing_items, outfits, user_preferences, outfit_feedback
"""

import os
import json
import datetime
from typing import Optional

from sqlalchemy import (
    Column, Integer, String, Float, Boolean, DateTime, Text,
    ForeignKey, create_engine, event,
)
from sqlalchemy.orm import (
    DeclarativeBase, Session, sessionmaker, relationship,
)

DB_PATH = os.getenv("DB_PATH", "data/fashion.db")
DATABASE_URL = f"sqlite:///{DB_PATH}"

engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False})

# Enable WAL mode for better concurrency
@event.listens_for(engine, "connect")
def _set_sqlite_pragma(dbapi_conn, _):
    cursor = dbapi_conn.cursor()
    cursor.execute("PRAGMA journal_mode=WAL;")
    cursor.close()

SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)


class Base(DeclarativeBase):
    pass


# ── Models ────────────────────────────────────────────────────────────────────

class ClothingItem(Base):
    __tablename__ = "clothing_items"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(String, default="default", index=True)
    image_path = Column(String, nullable=True)

    # AI-extracted attributes
    clothing_type = Column(String, nullable=False)          # shirt, pants, jacket, shoes, accessory
    sub_type = Column(String, nullable=True)                # t-shirt, dress-shirt, jeans, chinos …
    color_primary = Column(String, nullable=False)          # navy, white, black …
    color_secondary = Column(String, nullable=True)
    style = Column(String, nullable=False)                  # casual, formal, sport, smart_casual, streetwear
    pattern = Column(String, default="plain")               # plain, striped, printed, checkered, floral
    season = Column(String, default="all")                  # spring, summer, fall, winter, all
    fabric = Column(String, nullable=True)                  # cotton, wool, denim, polyester …

    # Metadata
    brand = Column(String, nullable=True)
    name = Column(String, nullable=True)
    times_worn = Column(Integer, default=0)
    is_favorite = Column(Boolean, default=False)
    created_at = Column(DateTime, default=datetime.datetime.utcnow)

    def to_dict(self):
        return {
            "id": self.id,
            "user_id": self.user_id,
            "image_path": self.image_path,
            "clothing_type": self.clothing_type,
            "sub_type": self.sub_type,
            "color_primary": self.color_primary,
            "color_secondary": self.color_secondary,
            "style": self.style,
            "pattern": self.pattern,
            "season": self.season,
            "fabric": self.fabric,
            "brand": self.brand,
            "name": self.name,
            "times_worn": self.times_worn,
            "is_favorite": self.is_favorite,
            "created_at": str(self.created_at),
        }


class OutfitLog(Base):
    __tablename__ = "outfit_logs"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(String, default="default", index=True)
    item_ids = Column(Text)            # JSON list of clothing item ids
    occasion = Column(String)
    style_mode = Column(String)
    score = Column(Float, nullable=True)
    feedback = Column(String, nullable=True)  # liked / disliked / neutral
    created_at = Column(DateTime, default=datetime.datetime.utcnow)

    def to_dict(self):
        return {
            "id": self.id,
            "item_ids": json.loads(self.item_ids) if self.item_ids else [],
            "occasion": self.occasion,
            "style_mode": self.style_mode,
            "score": self.score,
            "feedback": self.feedback,
            "created_at": str(self.created_at),
        }


class UserPreference(Base):
    __tablename__ = "user_preferences"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(String, unique=True, default="default")
    favorite_colors = Column(Text, default="[]")        # JSON list
    preferred_styles = Column(Text, default="[]")        # JSON list
    avoided_colors = Column(Text, default="[]")          # JSON list
    avoided_types = Column(Text, default="[]")           # JSON list
    default_style_mode = Column(String, default="casual")
    budget_min = Column(Float, default=0)
    budget_max = Column(Float, default=200)

    def to_dict(self):
        return {
            "user_id": self.user_id,
            "favorite_colors": json.loads(self.favorite_colors),
            "preferred_styles": json.loads(self.preferred_styles),
            "avoided_colors": json.loads(self.avoided_colors),
            "avoided_types": json.loads(self.avoided_types),
            "default_style_mode": self.default_style_mode,
            "budget_min": self.budget_min,
            "budget_max": self.budget_max,
        }


# ── Helpers ───────────────────────────────────────────────────────────────────

def init_db():
    os.makedirs(os.path.dirname(DB_PATH) or ".", exist_ok=True)
    Base.metadata.create_all(bind=engine)


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
