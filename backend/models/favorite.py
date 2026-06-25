"""Favorites association table (many-to-many between users and recipes)."""

from sqlalchemy import Column, ForeignKey, Integer, Table

from database import Base

favorites_table = Table(
    "favorites",
    Base.metadata,
    Column(
        "user_id",
        Integer,
        ForeignKey("users.id", ondelete="CASCADE"),
        primary_key=True,
    ),
    Column(
        "recipe_id",
        Integer,
        ForeignKey("recipes.id", ondelete="CASCADE"),
        primary_key=True,
    ),
)
