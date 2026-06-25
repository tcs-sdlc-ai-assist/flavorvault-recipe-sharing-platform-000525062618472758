"""Recipe model."""

from datetime import datetime, timezone

from sqlalchemy import Column, DateTime, ForeignKey, Integer, String, Text
from sqlalchemy.orm import relationship

from database import Base
from models.favorite import favorites_table
from models.tag import recipe_tags


class Recipe(Base):
    """A user-submitted recipe."""

    __tablename__ = "recipes"

    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(
        Integer,
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
    )
    title = Column(String(200), nullable=False, index=True)
    description = Column(Text, nullable=False)
    prep_time = Column(Integer, nullable=False)
    cook_time = Column(Integer, nullable=False)
    servings = Column(Integer, nullable=False)
    created_at = Column(
        DateTime,
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
    )

    # --- relationships ---
    author = relationship(
        "User",
        back_populates="recipes",
        lazy="selectin",
    )
    ingredients = relationship(
        "Ingredient",
        back_populates="recipe",
        lazy="selectin",
    )
    steps = relationship(
        "Step",
        back_populates="recipe",
        lazy="selectin",
    )
    tags = relationship(
        "Tag",
        secondary=recipe_tags,
        back_populates="recipes",
        lazy="selectin",
    )
    reviews = relationship(
        "Review",
        back_populates="recipe",
        lazy="selectin",
    )
    favorited_by = relationship(
        "User",
        secondary=favorites_table,
        back_populates="favorites",
        lazy="selectin",
    )
