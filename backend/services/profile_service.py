"""Profile service — user profile queries and mutations."""

import logging

from email_validator import EmailNotValidError, validate_email
from sqlalchemy.orm import Session

from models.favorite import favorites_table
from models.recipe import Recipe
from models.user import User
from security import hash_password, verify_password

logger = logging.getLogger(__name__)


def get_user_by_id(db: Session, user_id: int) -> User | None:
    """Return the ``User`` with the given *user_id*, or ``None``."""
    return db.query(User).filter(User.id == user_id).first()


def update_profile(
    db: Session,
    user_id: int,
    display_name: str,
    email: str,
) -> tuple[User | None, list[str]]:
    """Update a user's display name and email.

    Returns ``(user, [])`` on success or ``(None, errors)`` on failure.
    """
    errors: list[str] = []

    user: User | None = db.query(User).filter(User.id == user_id).first()
    if user is None:
        errors.append("User not found.")
        return None, errors

    display_name = display_name.strip() if display_name else ""
    email = email.strip() if email else ""

    if not display_name:
        errors.append("Display name is required.")

    if not email:
        errors.append("Email is required.")
        return None, errors

    # --- email format validation ---
    try:
        validated = validate_email(email, check_deliverability=False)
        email = validated.normalized
    except EmailNotValidError:
        errors.append("Invalid email address.")

    if errors:
        return None, errors

    # --- uniqueness check (exclude current user) ---
    existing = (
        db.query(User)
        .filter(User.email == email, User.id != user_id)
        .first()
    )
    if existing is not None:
        errors.append("Email is already registered.")
        return None, errors

    # --- apply updates ---
    user.display_name = display_name
    user.email = email

    try:
        db.commit()
        db.refresh(user)
    except Exception as exc:
        db.rollback()
        logger.error("Failed to update profile for user %s: %s", user_id, exc)
        errors.append("An unexpected error occurred. Please try again.")
        return None, errors

    return user, []


def change_password(
    db: Session,
    user_id: int,
    current_password: str,
    new_password: str,
    confirm_password: str,
) -> list[str]:
    """Change a user's password.

    Returns an empty list on success or a list of error messages on failure.
    """
    errors: list[str] = []

    user: User | None = db.query(User).filter(User.id == user_id).first()
    if user is None:
        errors.append("User not found.")
        return errors

    if not verify_password(current_password, user.password_hash):
        errors.append("Current password is incorrect.")
        return errors

    if len(new_password) < 6:
        errors.append("New password must be at least 6 characters.")

    if new_password != confirm_password:
        errors.append("Passwords do not match.")

    if errors:
        return errors

    user.password_hash = hash_password(new_password)

    try:
        db.commit()
        db.refresh(user)
    except Exception as exc:
        db.rollback()
        logger.error("Failed to change password for user %s: %s", user_id, exc)
        errors.append("An unexpected error occurred. Please try again.")

    return errors


def get_user_recipes(db: Session, user_id: int) -> list[Recipe]:
    """Return all recipes authored by the given user."""
    return db.query(Recipe).filter(Recipe.user_id == user_id).all()


def get_user_favorites(db: Session, user_id: int) -> list[Recipe]:
    """Return all recipes the user has favorited."""
    return (
        db.query(Recipe)
        .join(favorites_table, favorites_table.c.recipe_id == Recipe.id)
        .filter(favorites_table.c.user_id == user_id)
        .all()
    )
