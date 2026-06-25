"""Recipe routes — browse, create, edit, delete, and favorite recipes."""

import logging
import math
from pathlib import Path
from typing import Optional

from fastapi import APIRouter, Depends, Form, HTTPException, Request, status
from fastapi.responses import RedirectResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session

from database import get_db
from flash import clear_flash, get_flash, set_flash
from security import get_current_user, get_optional_user
from services import favorite_service, recipe_service, review_service, tag_service

logger = logging.getLogger(__name__)

router = APIRouter(tags=["recipes"])

_TEMPLATES_DIR = Path(__file__).resolve().parent.parent / "templates"
templates = Jinja2Templates(directory=str(_TEMPLATES_DIR))

PER_PAGE = 12
REVIEW_PER_PAGE = 10


# ---------------------------------------------------------------------------
# Browse recipes
# ---------------------------------------------------------------------------


@router.get("/recipes")
def list_recipes(
    request: Request,
    search: Optional[str] = None,
    tag: Optional[str] = None,
    sort: str = "newest",
    page: int = 1,
    db: Session = Depends(get_db),
    user=Depends(get_optional_user),
):
    """Browse / search recipes with pagination, tag filter, and sort."""
    if sort not in ("newest", "rating", "reviews", "quickest"):
        sort = "newest"
    if page < 1:
        page = 1

    recipes, total_count = recipe_service.list_recipes(
        db, search=search, tag=tag, sort=sort, page=page, per_page=PER_PAGE,
    )
    total_pages = max(1, math.ceil(total_count / PER_PAGE))

    all_tags = tag_service.get_all_tags(db)

    flash = get_flash(request)

    response = templates.TemplateResponse(
        request,
        "recipes/list.html",
        context={
            "recipes": recipes,
            "total_pages": total_pages,
            "current_page": page,
            "tags": all_tags,
            "search": search or "",
            "sort": sort,
            "selected_tag": tag or "",
            "user": user,
            "flash": flash,
        },
    )
    clear_flash(response)
    return response


# ---------------------------------------------------------------------------
# Create recipe
# ---------------------------------------------------------------------------


@router.get("/recipes/new")
def new_recipe_form(
    request: Request,
    db: Session = Depends(get_db),
    user=Depends(get_current_user),
):
    """Render the empty recipe creation form."""
    all_tags = tag_service.get_all_tags(db)
    flash = get_flash(request)

    response = templates.TemplateResponse(
        request,
        "recipes/form.html",
        context={
            "user": user,
            "tags": all_tags,
            "recipe": None,
            "errors": [],
            "form_data": {},
            "flash": flash,
        },
    )
    clear_flash(response)
    return response


@router.post("/recipes/new")
async def create_recipe(
    request: Request,
    db: Session = Depends(get_db),
    user=Depends(get_current_user),
):
    """Handle recipe creation form submission."""
    form = await request.form()

    title = form.get("title", "")
    description = form.get("description", "")
    ingredients = form.getlist("ingredients")
    steps = form.getlist("steps")
    tags_str = form.get("tags", "")
    prep_time_raw = form.get("prep_time", "0")
    cook_time_raw = form.get("cook_time", "0")
    servings_raw = form.get("servings", "1")

    try:
        prep_time = int(prep_time_raw)
    except (ValueError, TypeError):
        prep_time = 0
    try:
        cook_time = int(cook_time_raw)
    except (ValueError, TypeError):
        cook_time = 0
    try:
        servings = int(servings_raw)
    except (ValueError, TypeError):
        servings = 0

    # Filter out empty ingredient / step entries
    ingredients = [i.strip() for i in ingredients if i and i.strip()]
    steps = [s.strip() for s in steps if s and s.strip()]

    recipe, errors = recipe_service.create_recipe(
        db,
        user_id=user.id,
        title=title,
        description=description,
        ingredients=ingredients,
        steps=steps,
        tags_str=tags_str,
        prep_time=prep_time,
        cook_time=cook_time,
        servings=servings,
    )

    if errors:
        all_tags = tag_service.get_all_tags(db)
        return templates.TemplateResponse(
            request,
            "recipes/form.html",
            context={
                "user": user,
                "tags": all_tags,
                "recipe": None,
                "errors": errors,
                "form_data": {
                    "title": title,
                    "description": description,
                    "ingredients": ingredients,
                    "steps": steps,
                    "tags": tags_str,
                    "prep_time": prep_time_raw,
                    "cook_time": cook_time_raw,
                    "servings": servings_raw,
                },
                "flash": None,
            },
            status_code=422,
        )

    response = RedirectResponse(
        url=f"/recipes/{recipe.id}",
        status_code=status.HTTP_303_SEE_OTHER,
    )
    set_flash(response, "Recipe created successfully!", "success")
    return response


# ---------------------------------------------------------------------------
# Recipe detail
# ---------------------------------------------------------------------------


@router.get("/recipes/{recipe_id}")
def recipe_detail(
    request: Request,
    recipe_id: int,
    page: int = 1,
    db: Session = Depends(get_db),
    user=Depends(get_optional_user),
):
    """Show a single recipe with reviews."""
    recipe = recipe_service.get_recipe(db, recipe_id)
    if recipe is None:
        raise HTTPException(status_code=404, detail="Recipe not found")

    if page < 1:
        page = 1

    reviews, review_total = review_service.get_reviews_for_recipe(
        db, recipe_id=recipe_id, page=page, per_page=REVIEW_PER_PAGE,
    )
    review_total_pages = max(1, math.ceil(review_total / REVIEW_PER_PAGE))

    is_favorited = False
    user_review = None
    if user is not None:
        is_favorited = favorite_service.is_favorited(db, user_id=user.id, recipe_id=recipe_id)
        user_review = review_service.get_user_review(db, recipe_id=recipe_id, user_id=user.id)

    flash = get_flash(request)

    # Compute average rating and review count from the recipe's reviews
    all_recipe_reviews = recipe.reviews if recipe.reviews else []
    review_count = len(all_recipe_reviews)
    average_rating = (
        round(sum(r.stars for r in all_recipe_reviews) / review_count, 1)
        if review_count > 0
        else 0
    )

    response = templates.TemplateResponse(
        request,
        "recipes/detail.html",
        context={
            "recipe": recipe,
            "reviews": reviews,
            "review_total_pages": review_total_pages,
            "review_current_page": page,
            "is_favorited": is_favorited,
            "user_review": user_review,
            "user": user,
            "flash": flash,
            "average_rating": average_rating,
            "review_count": review_count,
        },
    )
    clear_flash(response)
    return response


# ---------------------------------------------------------------------------
# Edit recipe
# ---------------------------------------------------------------------------


@router.get("/recipes/{recipe_id}/edit")
def edit_recipe_form(
    request: Request,
    recipe_id: int,
    db: Session = Depends(get_db),
    user=Depends(get_current_user),
):
    """Render the pre-filled recipe edit form."""
    recipe = recipe_service.get_recipe(db, recipe_id)
    if recipe is None:
        raise HTTPException(status_code=404, detail="Recipe not found")

    if recipe.user_id != user.id and not user.is_admin:
        raise HTTPException(status_code=403, detail="Not authorised to edit this recipe")

    all_tags = tag_service.get_all_tags(db)
    flash = get_flash(request)

    response = templates.TemplateResponse(
        request,
        "recipes/form.html",
        context={
            "user": user,
            "tags": all_tags,
            "recipe": recipe,
            "errors": [],
            "form_data": {},
            "flash": flash,
        },
    )
    clear_flash(response)
    return response


@router.post("/recipes/{recipe_id}/edit")
async def edit_recipe(
    request: Request,
    recipe_id: int,
    db: Session = Depends(get_db),
    user=Depends(get_current_user),
):
    """Handle recipe edit form submission."""
    existing_recipe = recipe_service.get_recipe(db, recipe_id)
    if existing_recipe is None:
        raise HTTPException(status_code=404, detail="Recipe not found")

    if existing_recipe.user_id != user.id and not user.is_admin:
        raise HTTPException(status_code=403, detail="Not authorised to edit this recipe")

    form = await request.form()

    title = form.get("title", "")
    description = form.get("description", "")
    ingredients = form.getlist("ingredients")
    steps = form.getlist("steps")
    tags_str = form.get("tags", "")
    prep_time_raw = form.get("prep_time", "0")
    cook_time_raw = form.get("cook_time", "0")
    servings_raw = form.get("servings", "1")

    try:
        prep_time = int(prep_time_raw)
    except (ValueError, TypeError):
        prep_time = 0
    try:
        cook_time = int(cook_time_raw)
    except (ValueError, TypeError):
        cook_time = 0
    try:
        servings = int(servings_raw)
    except (ValueError, TypeError):
        servings = 0

    ingredients = [i.strip() for i in ingredients if i and i.strip()]
    steps = [s.strip() for s in steps if s and s.strip()]

    recipe, errors = recipe_service.edit_recipe(
        db,
        recipe_id=recipe_id,
        user_id=user.id,
        is_admin=user.is_admin,
        title=title,
        description=description,
        ingredients=ingredients,
        steps=steps,
        tags_str=tags_str,
        prep_time=prep_time,
        cook_time=cook_time,
        servings=servings,
    )

    if errors:
        all_tags = tag_service.get_all_tags(db)
        return templates.TemplateResponse(
            request,
            "recipes/form.html",
            context={
                "user": user,
                "tags": all_tags,
                "recipe": existing_recipe,
                "errors": errors,
                "form_data": {
                    "title": title,
                    "description": description,
                    "ingredients": ingredients,
                    "steps": steps,
                    "tags": tags_str,
                    "prep_time": prep_time_raw,
                    "cook_time": cook_time_raw,
                    "servings": servings_raw,
                },
                "flash": None,
            },
            status_code=422,
        )

    response = RedirectResponse(
        url=f"/recipes/{recipe_id}",
        status_code=status.HTTP_303_SEE_OTHER,
    )
    set_flash(response, "Recipe updated successfully!", "success")
    return response


# ---------------------------------------------------------------------------
# Delete recipe
# ---------------------------------------------------------------------------


@router.post("/recipes/{recipe_id}/delete")
def delete_recipe(
    request: Request,
    recipe_id: int,
    db: Session = Depends(get_db),
    user=Depends(get_current_user),
):
    """Delete a recipe and redirect to the browse page."""
    deleted = recipe_service.delete_recipe(
        db, recipe_id=recipe_id, user_id=user.id, is_admin=user.is_admin,
    )
    if not deleted:
        raise HTTPException(status_code=404, detail="Recipe not found or not authorised")

    response = RedirectResponse(
        url="/recipes",
        status_code=status.HTTP_303_SEE_OTHER,
    )
    set_flash(response, "Recipe deleted.", "success")
    return response


# ---------------------------------------------------------------------------
# Toggle favorite
# ---------------------------------------------------------------------------


@router.post("/recipes/{recipe_id}/favorite")
def toggle_favorite(
    request: Request,
    recipe_id: int,
    db: Session = Depends(get_db),
    user=Depends(get_current_user),
):
    """Toggle the current user's favorite on a recipe."""
    recipe = recipe_service.get_recipe(db, recipe_id)
    if recipe is None:
        raise HTTPException(status_code=404, detail="Recipe not found")

    now_favorited = favorite_service.toggle_favorite(db, user_id=user.id, recipe_id=recipe_id)

    response = RedirectResponse(
        url=f"/recipes/{recipe_id}",
        status_code=status.HTTP_303_SEE_OTHER,
    )
    if now_favorited:
        set_flash(response, "Recipe added to favorites!", "success")
    else:
        set_flash(response, "Recipe removed from favorites.", "info")
    return response
