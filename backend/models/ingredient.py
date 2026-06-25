"""Ingredient model."""

from sqlalchemy import Column, ForeignKey, Integer, Text
from sqlalchemy.orm import relationship

from database import Base


class Ingredient(Base):
    """A single ingredient line belonging to a recipe."""

    __tablename__ = "ingredients"

    id = Column(Integer, primary_key=True, autoincrement=True)
    recipe_id = Column(
        Integer,
        ForeignKey("recipes.id", ondelete="CASCADE"),
        nullable=False,
    )
    text = Column(Text, nullable=False)
    position = Column(Integer, nullable=False)

    # --- relationships ---
    recipe = relationship(
        "Recipe",
        back_populates="ingredients",
        lazy="selectin",
    )
