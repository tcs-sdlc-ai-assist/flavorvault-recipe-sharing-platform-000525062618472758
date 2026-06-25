"""Recipe service — CRUD and search operations for recipes."""

from __future__ import annotations

import logging
from datetime import datetime, timedelta, timezone

from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from models.ingredient import Ingredient
from models.recipe import Recipe
from models.review import Review
from models.step import Step
from models.tag import Tag, recipe_tags

logger = logging.getLogger(__name__)


def _get_or_create_tag(db: Session, name: str) -> Tag:
    """Return an existing tag or create a new one (case-insensitive)."""
    normalised = name.strip().lower()
    tag = db.execute(select(Tag).where(func.lower(Tag.name) == normalised)).scalar_one_or_none()
    if tag is None:
        tag = Tag(name=normalised)
        db.add(tag)
        db.flush()
    return tag


def _validate_recipe_fields(
    title: str,
    description: str,
    ingredients: list[str],
    steps: list[str],
    prep_time: int,
    cook_time: int,
    servings: int,
) -> list[str]:
    """Return a list of validation error strings (empty when valid)."""
    errors: list[str] = []
    if not title or not title.strip():
        errors.append("Title is required.")
    elif len(title.strip()) > 200:
        errors.append("Title must be 200 characters or fewer.")
    if not description or not description.strip():
        errors.append("Description is required.")
    elif len(description.strip()) > 1000:
        errors.append("Description must be 1000 characters or fewer.")
    if not ingredients or len(ingredients) < 1:
        errors.append("At least one ingredient is required.")
    if not steps or len(steps) < 1:
        errors.append("At least one step is required.")
    if prep_time is None or prep_time <= 0:
        errors.append("Prep time must be greater than 0.")
    if cook_time is None or cook_time <= 0:
        errors.append("Cook time must be greater than 0.")
    if servings is None or servings < 1 or servings > 50:
        errors.append("Servings must be between 1 and 50.")
    return errors


def create_recipe(
    db: Session,
    user_id: int,
    title: str,
    description: str,
    ingredients: list[str],
    steps: list[str],
    tags_str: str,
    prep_time: int,
    cook_time: int,
    servings: int,
) -> tuple[Recipe | None, list[str]]:
    """Create a new recipe with ingredients, steps, and tags.

    Returns ``(recipe, [])`` on success or ``(None, errors)`` on validation failure.
    """
    errors = _validate_recipe_fields(title, description, ingredients, steps, prep_time, cook_time, servings)
    if errors:
        return None, errors

    try:
        recipe = Recipe(
            user_id=user_id,
            title=title.strip(),
            description=description.strip(),
            prep_time=prep_time,
            cook_time=cook_time,
            servings=servings,
        )
        db.add(recipe)
        db.flush()

        for idx, text in enumerate(ingredients, start=1):
            db.add(Ingredient(recipe_id=recipe.id, text=text.strip(), position=idx))

        for idx, text in enumerate(steps, start=1):
            db.add(Step(recipe_id=recipe.id, text=text.strip(), position=idx))

        if tags_str:
            tag_names = {t.strip().lower() for t in tags_str.split(",") if t.strip()}
            for tag_name in tag_names:
                tag = _get_or_create_tag(db, tag_name)
                recipe.tags.append(tag)

        db.commit()
        db.refresh(recipe)
        return recipe, []
    except Exception:
        db.rollback()
        logger.exception("Failed to create recipe")
        return None, ["An unexpected error occurred while creating the recipe."]


def get_recipe(db: Session, recipe_id: int) -> Recipe | None:
    """Return a single recipe by id or ``None``."""
    return db.execute(select(Recipe).where(Recipe.id == recipe_id)).scalar_one_or_none()


def list_recipes(
    db: Session,
    search: str | None = None,
    tag: str | None = None,
    sort: str = "newest",
    page: int = 1,
    per_page: int = 12,
) -> tuple[list[Recipe], int]:
    """Return a paginated list of recipes with optional search, tag filter, and sort.

    Returns ``(recipes, total_count)``.
    """
    stmt = select(Recipe)

    if search:
        pattern = f"%{search}%"
        stmt = stmt.where(
            or_(
                Recipe.title.ilike(pattern),
                Recipe.id.in_(
                    select(Ingredient.recipe_id).where(Ingredient.text.ilike(pattern))
                ),
                Recipe.id.in_(
                    select(recipe_tags.c.recipe_id)
                    .join(Tag, Tag.id == recipe_tags.c.tag_id)
                    .where(Tag.name.ilike(pattern))
                ),
            )
        )

    if tag:
        stmt = stmt.where(
            Recipe.id.in_(
                select(recipe_tags.c.recipe_id)
                .join(Tag, Tag.id == recipe_tags.c.tag_id)
                .where(func.lower(Tag.name) == tag.strip().lower())
            )
        )

    # Count before sorting/pagination
    count_stmt = select(func.count()).select_from(stmt.subquery())
    total_count: int = db.execute(count_stmt).scalar_one()

    # Sorting
    if sort == "rating":
        avg_sub = (
            select(
                Review.recipe_id,
                func.coalesce(func.avg(Review.stars), 0).label("avg_stars"),
            )
            .group_by(Review.recipe_id)
            .subquery()
        )
        stmt = stmt.outerjoin(avg_sub, Recipe.id == avg_sub.c.recipe_id).order_by(
            avg_sub.c.avg_stars.desc()
        )
    elif sort == "reviews":
        cnt_sub = (
            select(
                Review.recipe_id,
                func.count(Review.id).label("review_count"),
            )
            .group_by(Review.recipe_id)
            .subquery()
        )
        stmt = stmt.outerjoin(cnt_sub, Recipe.id == cnt_sub.c.recipe_id).order_by(
            cnt_sub.c.review_count.desc()
        )
    elif sort == "quickest":
        stmt = stmt.order_by(Recipe.cook_time.asc())
    else:
        # default: newest
        stmt = stmt.order_by(Recipe.created_at.desc())

    offset = (page - 1) * per_page
    stmt = stmt.offset(offset).limit(per_page)

    recipes = list(db.execute(stmt).scalars().all())
    return recipes, total_count


def edit_recipe(
    db: Session,
    recipe_id: int,
    user_id: int,
    is_admin: bool,
    title: str,
    description: str,
    ingredients: list[str],
    steps: list[str],
    tags_str: str,
    prep_time: int,
    cook_time: int,
    servings: int,
) -> tuple[Recipe | None, list[str]]:
    """Update an existing recipe.

    Returns ``(recipe, [])`` on success or ``(None, errors)`` on failure.
    """
    recipe = db.execute(select(Recipe).where(Recipe.id == recipe_id)).scalar_one_or_none()
    if recipe is None:
        return None, ["Recipe not found."]

    if recipe.user_id != user_id and not is_admin:
        return None, ["You do not have permission to edit this recipe."]

    errors = _validate_recipe_fields(title, description, ingredients, steps, prep_time, cook_time, servings)
    if errors:
        return None, errors

    try:
        recipe.title = title.strip()
        recipe.description = description.strip()
        recipe.prep_time = prep_time
        recipe.cook_time = cook_time
        recipe.servings = servings

        # Replace ingredients
        for ing in list(recipe.ingredients):
            db.delete(ing)
        db.flush()
        for idx, text in enumerate(ingredients, start=1):
            db.add(Ingredient(recipe_id=recipe.id, text=text.strip(), position=idx))

        # Replace steps
        for step in list(recipe.steps):
            db.delete(step)
        db.flush()
        for idx, text in enumerate(steps, start=1):
            db.add(Step(recipe_id=recipe.id, text=text.strip(), position=idx))

        # Replace tags
        recipe.tags.clear()
        if tags_str:
            tag_names = {t.strip().lower() for t in tags_str.split(",") if t.strip()}
            for tag_name in tag_names:
                tag_obj = _get_or_create_tag(db, tag_name)
                recipe.tags.append(tag_obj)

        db.commit()
        db.refresh(recipe)
        return recipe, []
    except Exception:
        db.rollback()
        logger.exception("Failed to edit recipe %s", recipe_id)
        return None, ["An unexpected error occurred while updating the recipe."]


def delete_recipe(db: Session, recipe_id: int, user_id: int, is_admin: bool) -> bool:
    """Delete a recipe if the caller owns it or is an admin.

    Returns ``True`` on success, ``False`` otherwise.
    """
    recipe = db.execute(select(Recipe).where(Recipe.id == recipe_id)).scalar_one_or_none()
    if recipe is None:
        return False
    if recipe.user_id != user_id and not is_admin:
        return False
    try:
        db.delete(recipe)
        db.commit()
        return True
    except Exception:
        db.rollback()
        logger.exception("Failed to delete recipe %s", recipe_id)
        return False


def get_all_tags(db: Session) -> list[Tag]:
    """Return every tag ordered alphabetically."""
    return list(db.execute(select(Tag).order_by(Tag.name.asc())).scalars().all())
