"""Idempotent database seeder — creates the admin user and initial tags."""

import logging

from sqlalchemy.orm import Session

from models.tag import Tag
from models.user import User
from security import hash_password

logger = logging.getLogger(__name__)

INITIAL_TAGS: list[str] = [
    "Breakfast",
    "Lunch",
    "Dinner",
    "Dessert",
    "Snack",
    "Vegetarian",
    "Vegan",
    "Gluten-Free",
    "Quick & Easy",
    "Comfort Food",
]


def seed_database(db: Session) -> None:
    """Populate the database with seed data if it does not already exist.

    This function is **idempotent** — it checks for existing records before
    inserting so it is safe to call on every startup.
    """
    try:
        _seed_admin(db)
        _seed_tags(db)
        db.commit()
        logger.info("Database seeding completed successfully.")
    except Exception as exc:
        db.rollback()
        logger.error("Database seeding failed: %s", exc)


def _seed_admin(db: Session) -> None:
    """Create the default admin user if one does not already exist."""
    existing: User | None = db.query(User).filter(User.username == "admin").first()
    if existing is not None:
        logger.info("Admin user already exists — skipping.")
        return

    admin = User(
        display_name="Admin",
        email="admin@flavorvault.com",
        username="admin",
        password_hash=hash_password("admin123"),
        is_admin=True,
    )
    db.add(admin)
    logger.info("Admin user created (username=admin).")


def _seed_tags(db: Session) -> None:
    """Create the initial set of tags if the tags table is empty."""
    tag_count: int = db.query(Tag).count()
    if tag_count > 0:
        logger.info("Tags already exist (%d found) — skipping.", tag_count)
        return

    for name in INITIAL_TAGS:
        db.add(Tag(name=name))
    logger.info("Created %d initial tags.", len(INITIAL_TAGS))
