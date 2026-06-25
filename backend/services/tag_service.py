"""Tag service — CRUD operations for recipe tags."""

from __future__ import annotations

import logging

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from models.tag import Tag

logger = logging.getLogger(__name__)


def get_all_tags(db: Session) -> list[Tag]:
    """Return every tag ordered alphabetically."""
    return list(db.execute(select(Tag).order_by(Tag.name.asc())).scalars().all())


def get_or_create_tag(db: Session, name: str) -> Tag:
    """Return an existing tag or create a new one (case-insensitive)."""
    normalised = name.strip().lower()
    tag = db.execute(
        select(Tag).where(func.lower(Tag.name) == normalised)
    ).scalar_one_or_none()
    if tag is None:
        tag = Tag(name=normalised)
        db.add(tag)
        db.flush()
    return tag


def create_tag(db: Session, name: str) -> tuple[Tag | None, str | None]:
    """Create a new tag.

    Returns ``(tag, None)`` on success or ``(None, error_message)`` on failure.
    """
    normalised = name.strip().lower()
    if not normalised:
        return None, "Tag name is required."

    existing = db.execute(
        select(Tag).where(func.lower(Tag.name) == normalised)
    ).scalar_one_or_none()
    if existing is not None:
        return None, "A tag with this name already exists."

    try:
        tag = Tag(name=normalised)
        db.add(tag)
        db.commit()
        db.refresh(tag)
        return tag, None
    except Exception:
        db.rollback()
        logger.exception("Failed to create tag '%s'", normalised)
        return None, "An unexpected error occurred while creating the tag."


def edit_tag(db: Session, tag_id: int, name: str) -> tuple[Tag | None, str | None]:
    """Rename an existing tag.

    Returns ``(tag, None)`` on success or ``(None, error_message)`` on failure.
    """
    tag = db.execute(select(Tag).where(Tag.id == tag_id)).scalar_one_or_none()
    if tag is None:
        return None, "Tag not found."

    normalised = name.strip().lower()
    if not normalised:
        return None, "Tag name is required."

    duplicate = db.execute(
        select(Tag).where(func.lower(Tag.name) == normalised, Tag.id != tag_id)
    ).scalar_one_or_none()
    if duplicate is not None:
        return None, "A tag with this name already exists."

    try:
        tag.name = normalised
        db.commit()
        db.refresh(tag)
        return tag, None
    except Exception:
        db.rollback()
        logger.exception("Failed to edit tag %s", tag_id)
        return None, "An unexpected error occurred while updating the tag."


def delete_tag(db: Session, tag_id: int) -> bool:
    """Delete a tag by id.

    Returns ``True`` on success, ``False`` if the tag was not found.
    """
    tag = db.execute(select(Tag).where(Tag.id == tag_id)).scalar_one_or_none()
    if tag is None:
        return False
    try:
        db.delete(tag)
        db.commit()
        return True
    except Exception:
        db.rollback()
        logger.exception("Failed to delete tag %s", tag_id)
        return False
