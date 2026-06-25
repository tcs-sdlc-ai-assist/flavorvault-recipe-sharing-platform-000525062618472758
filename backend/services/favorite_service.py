"""Favorite service — toggle and query recipe favorites."""

from __future__ import annotations

import logging

from sqlalchemy import delete, insert, select
from sqlalchemy.orm import Session

from models.favorite import favorites_table

logger = logging.getLogger(__name__)


def toggle_favorite(db: Session, user_id: int, recipe_id: int) -> bool:
    """Toggle a recipe favorite for a user.

    Returns ``True`` if the recipe is now favorited, ``False`` if unfavorited.
    """
    existing = db.execute(
        select(favorites_table).where(
            favorites_table.c.user_id == user_id,
            favorites_table.c.recipe_id == recipe_id,
        )
    ).first()

    try:
        if existing is not None:
            db.execute(
                delete(favorites_table).where(
                    favorites_table.c.user_id == user_id,
                    favorites_table.c.recipe_id == recipe_id,
                )
            )
            db.commit()
            return False

        db.execute(
            insert(favorites_table).values(user_id=user_id, recipe_id=recipe_id)
        )
        db.commit()
        return True
    except Exception:
        db.rollback()
        logger.exception(
            "Failed to toggle favorite for user %s, recipe %s", user_id, recipe_id
        )
        raise


def is_favorited(db: Session, user_id: int, recipe_id: int) -> bool:
    """Return ``True`` if the user has favorited the recipe."""
    row = db.execute(
        select(favorites_table).where(
            favorites_table.c.user_id == user_id,
            favorites_table.c.recipe_id == recipe_id,
        )
    ).first()
    return row is not None
