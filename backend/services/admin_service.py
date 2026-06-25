"""Admin service — dashboard stats and administrative actions."""

from __future__ import annotations

import logging
from datetime import datetime, timedelta, timezone

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from models.recipe import Recipe
from models.review import Review
from models.user import User

logger = logging.getLogger(__name__)


def get_dashboard_stats(db: Session) -> dict[str, int]:
    """Return aggregate statistics for the admin dashboard."""
    total_recipes: int = db.execute(select(func.count(Recipe.id))).scalar_one()
    total_users: int = db.execute(select(func.count(User.id))).scalar_one()
    total_reviews: int = db.execute(select(func.count(Review.id))).scalar_one()

    one_week_ago = datetime.now(timezone.utc) - timedelta(days=7)
    recipes_this_week: int = db.execute(
        select(func.count(Recipe.id)).where(Recipe.created_at >= one_week_ago)
    ).scalar_one()

    return {
        "total_recipes": total_recipes,
        "total_users": total_users,
        "total_reviews": total_reviews,
        "recipes_this_week": recipes_this_week,
    }


def list_recent_reviews(db: Session, limit: int = 20) -> list[Review]:
    """Return the most recent reviews across all recipes."""
    stmt = select(Review).order_by(Review.created_at.desc()).limit(limit)
    return list(db.execute(stmt).scalars().all())


def list_users(db: Session) -> list[User]:
    """Return all users ordered by creation date (newest first)."""
    return list(
        db.execute(select(User).order_by(User.created_at.desc())).scalars().all()
    )


def delete_user(
    db: Session, user_id: int, current_user_id: int
) -> tuple[bool, str | None]:
    """Delete a user account.

    Cannot delete yourself or the seed admin (``username='admin'``).
    Returns ``(True, None)`` on success or ``(False, reason)`` on failure.
    """
    if user_id == current_user_id:
        return False, "You cannot delete your own account."

    user = db.execute(select(User).where(User.id == user_id)).scalar_one_or_none()
    if user is None:
        return False, "User not found."

    if user.username == "admin":
        return False, "The seed admin account cannot be deleted."

    try:
        db.delete(user)
        db.commit()
        return True, None
    except Exception:
        db.rollback()
        logger.exception("Failed to delete user %s", user_id)
        return False, "An unexpected error occurred while deleting the user."


def delete_review_admin(db: Session, review_id: int) -> bool:
    """Delete any review by id (admin-only).

    Returns ``True`` on success, ``False`` if the review was not found.
    """
    review = db.execute(
        select(Review).where(Review.id == review_id)
    ).scalar_one_or_none()
    if review is None:
        return False
    try:
        db.delete(review)
        db.commit()
        return True
    except Exception:
        db.rollback()
        logger.exception("Failed to admin-delete review %s", review_id)
        return False
