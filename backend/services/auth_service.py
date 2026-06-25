"""Authentication service — registration and login helpers."""

import logging
import re

from email_validator import EmailNotValidError, validate_email
from sqlalchemy.orm import Session

from models.user import User
from security import hash_password, verify_password

logger = logging.getLogger(__name__)


def register_user(
    db: Session,
    display_name: str,
    email: str,
    username: str,
    password: str,
    confirm_password: str,
) -> tuple[User | None, list[str]]:
    """Create a new user account after validating all inputs.

    Returns ``(user, [])`` on success or ``(None, errors)`` on failure.
    """
    errors: list[str] = []

    # --- required-field checks ---
    if not display_name or not display_name.strip():
        errors.append("Display name is required.")
    if not email or not email.strip():
        errors.append("Email is required.")
    if not username or not username.strip():
        errors.append("Username is required.")
    if not password:
        errors.append("Password is required.")
    if not confirm_password:
        errors.append("Confirm password is required.")

    if errors:
        return None, errors

    display_name = display_name.strip()
    email = email.strip()
    username = username.strip()

    # --- format validation ---
    try:
        validated = validate_email(email, check_deliverability=False)
        email = validated.normalized
    except EmailNotValidError:
        errors.append("Invalid email address.")

    if not re.fullmatch(r"[A-Za-z0-9]{3,20}", username):
        errors.append("Username must be alphanumeric and between 3 and 20 characters.")

    if len(password) < 6:
        errors.append("Password must be at least 6 characters.")

    if password != confirm_password:
        errors.append("Passwords do not match.")

    if errors:
        return None, errors

    # --- uniqueness checks ---
    if db.query(User).filter(User.email == email).first() is not None:
        errors.append("Email is already registered.")

    if db.query(User).filter(User.username == username).first() is not None:
        errors.append("Username is already taken.")

    if errors:
        return None, errors

    # --- create user ---
    user = User(
        display_name=display_name,
        email=email,
        username=username,
        password_hash=hash_password(password),
    )
    try:
        db.add(user)
        db.commit()
        db.refresh(user)
    except Exception as exc:
        db.rollback()
        logger.error("Failed to create user: %s", exc)
        errors.append("An unexpected error occurred. Please try again.")
        return None, errors

    return user, []


def authenticate_user(
    db: Session,
    username: str,
    password: str,
) -> User | None:
    """Return the ``User`` if *username* and *password* are valid, else ``None``."""
    user: User | None = db.query(User).filter(User.username == username).first()
    if user is None:
        return None
    if not verify_password(password, user.password_hash):
        return None
    return user
