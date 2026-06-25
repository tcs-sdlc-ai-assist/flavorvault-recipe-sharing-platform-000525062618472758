"""Review model."""

from datetime import datetime, timezone

from sqlalchemy import (
    CheckConstraint,
    Column,
    DateTime,
    ForeignKey,
    Integer,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import relationship

from database import Base


class Review(Base):
    """A star-rating review left by a user on a recipe."""

    __tablename__ = "reviews"
    __table_args__ = (
        UniqueConstraint("recipe_id", "user_id", name="uq_review_recipe_user"),
    )

    id = Column(Integer, primary_key=True, autoincrement=True)
    recipe_id = Column(
        Integer,
        ForeignKey("recipes.id", ondelete="CASCADE"),
        nullable=False,
    )
    user_id = Column(
        Integer,
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
    )
    stars = Column(
        Integer,
        CheckConstraint("stars >= 1 AND stars <= 5"),
        nullable=False,
    )
    text = Column(Text, nullable=True)
    created_at = Column(
        DateTime,
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
    )

    # --- relationships ---
    recipe = relationship(
        "Recipe",
        back_populates="reviews",
        lazy="selectin",
    )
    user = relationship(
        "User",
        back_populates="reviews",
        lazy="selectin",
    )
