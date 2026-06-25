"""User model."""

from datetime import datetime, timezone

from sqlalchemy import Boolean, Column, DateTime, Integer, String
from sqlalchemy.orm import relationship

from database import Base
from models.favorite import favorites_table


class User(Base):
    """Application user account."""

    __tablename__ = "users"

    id = Column(Integer, primary_key=True, autoincrement=True)
    display_name = Column(String(100), nullable=False)
    email = Column(String(255), nullable=False, unique=True)
    username = Column(String(20), nullable=False, unique=True)
    password_hash = Column(String(255), nullable=False)
    is_admin = Column(Boolean, default=False, nullable=False)
    created_at = Column(
        DateTime,
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
    )

    # --- relationships ---
    recipes = relationship(
        "Recipe",
        back_populates="author",
        lazy="selectin",
    )
    reviews = relationship(
        "Review",
        back_populates="user",
        lazy="selectin",
    )
    favorites = relationship(
        "Recipe",
        secondary=favorites_table,
        back_populates="favorited_by",
        lazy="selectin",
    )
