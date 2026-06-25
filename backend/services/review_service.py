"""Review service — CRUD operations for recipe reviews."""

from __future__ import annotations

import logging

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from models.review import Review

logger = logging.getLogger(__name__)


def _validate_review(stars: int, text: str | None) -> list[str]:
    """Return validation errors for review fields."""
    errors: list[str] = []
    if stars is None or stars < 1 or stars > 5:
        errors.append("Stars must be between 1 and 5.")
    if text and len(text) > 1000:
        errors.append("Review text must be 1000 characters or fewer.")
    return errors


def add_review(
    db: Session,
    recipe_id: int,
    user_id: int,
    stars: int,
    text: str | None,
) -> tuple[Review | None, list[str]]:
    """Create a review for a recipe.

    Returns ``(review, [])`` on success or ``(None, errors)`` on failure.
    """
    errors = _validate_review(stars, text)
    if errors:
        return None, errors

    existing = db.execute(
        select(Review).where(Review.recipe_id == recipe_id, Review.user_id == user_id)
    ).scalar_one_or_none()
    if existing is not None:
        return None, ["You have already reviewed this recipe."]

    try:
        review = Review(
            recipe_id=recipe_id,
            user_id=user_id,
            stars=stars,
            text=text.strip() if text else None,
        )
        db.add(review)
        db.commit()
        db.refresh(review)
        return review, []
    except Exception:
        db.rollback()
        logger.exception("Failed to add review for recipe %s", recipe_id)
        return None, ["An unexpected error occurred while adding the review."]


def get_reviews_for_recipe(
    db: Session,
    recipe_id: int,
    page: int = 1,
    per_page: int = 10,
) -> tuple[list[Review], int]:
    """Return paginated reviews for a recipe, newest first.

    Returns ``(reviews, total_count)``.
    """
    base = select(Review).where(Review.recipe_id == recipe_id)

    total: int = db.execute(
        select(func.count()).select_from(base.subquery())
    ).scalar_one()

    offset = (page - 1) * per_page
    stmt = base.order_by(Review.created_at.desc()).offset(offset).limit(per_page)
    reviews = list(db.execute(stmt).scalars().all())
    return reviews, total


def edit_review(
    db: Session,
    review_id: int,
    user_id: int,
    stars: int,
    text: str | None,
) -> tuple[Review | None, list[str]]:
    """Update an existing review.

    Returns ``(review, [])`` on success or ``(None, errors)`` on failure.
    """
    review = db.execute(select(Review).where(Review.id == review_id)).scalar_one_or_none()
    if review is None:
        return None, ["Review not found."]
    if review.user_id != user_id:
        return None, ["You do not have permission to edit this review."]

    errors = _validate_review(stars, text)
    if errors:
        return None, errors

    try:
        review.stars = stars
        review.text = text.strip() if text else None
        db.commit()
        db.refresh(review)
        return review, []
    except Exception:
        db.rollback()
        logger.exception("Failed to edit review %s", review_id)
        return None, ["An unexpected error occurred while updating the review."]


def delete_review(
    db: Session,
    review_id: int,
    user_id: int,
    is_admin: bool = False,
) -> bool:
    """Delete a review if the caller owns it or is an admin.

    Returns ``True`` on success, ``False`` otherwise.
    """
    review = db.execute(select(Review).where(Review.id == review_id)).scalar_one_or_none()
    if review is None:
        return False
    if review.user_id != user_id and not is_admin:
        return False
    try:
        db.delete(review)
        db.commit()
        return True
    except Exception:
        db.rollback()
        logger.exception("Failed to delete review %s", review_id)
        return False


def get_user_review(db: Session, recipe_id: int, user_id: int) -> Review | None:
    """Return the review a specific user left on a recipe, or ``None``."""
    return db.execute(
        select(Review).where(Review.recipe_id == recipe_id, Review.user_id == user_id)
    ).scalar_one_or_none()
