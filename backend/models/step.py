"""Step model."""

from sqlalchemy import Column, ForeignKey, Integer, Text
from sqlalchemy.orm import relationship

from database import Base


class Step(Base):
    """A single preparation step belonging to a recipe."""

    __tablename__ = "steps"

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
        back_populates="steps",
        lazy="selectin",
    )
