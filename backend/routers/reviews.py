"""Review routes — submit, edit, and delete recipe reviews."""

import logging
from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException, Request, status
from fastapi.responses import RedirectResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session

from database import get_db
from flash import set_flash
from security import get_current_user
from services import recipe_service, review_service

logger = logging.getLogger(__name__)

router = APIRouter(tags=["reviews"])

_TEMPLATES_DIR = Path(__file__).resolve().parent.parent / "templates"
templates = Jinja2Templates(directory=str(_TEMPLATES_DIR))


# ---------------------------------------------------------------------------
# Submit or update a review
# ---------------------------------------------------------------------------


@router.post("/recipes/{recipe_id}/review")
async def submit_review(
    request: Request,
    recipe_id: int,
    db: Session = Depends(get_db),
    user=Depends(get_current_user),
):
    """Create a new review or update the user's existing review for a recipe."""
    recipe = recipe_service.get_recipe(db, recipe_id)
    if recipe is None:
        raise HTTPException(status_code=404, detail="Recipe not found")

    form = await request.form()

    stars_raw = form.get("stars", "0")
    text = form.get("text", "")

    try:
        stars = int(stars_raw)
    except (ValueError, TypeError):
        stars = 0

    text = text.strip() if text else None

    existing_review = review_service.get_user_review(db, recipe_id=recipe_id, user_id=user.id)

    if existing_review is not None:
        review, errors = review_service.edit_review(
            db,
            review_id=existing_review.id,
            user_id=user.id,
            stars=stars,
            text=text,
        )
    else:
        review, errors = review_service.add_review(
            db,
            recipe_id=recipe_id,
            user_id=user.id,
            stars=stars,
            text=text,
        )

    response = RedirectResponse(
        url=f"/recipes/{recipe_id}",
        status_code=status.HTTP_303_SEE_OTHER,
    )

    if errors:
        set_flash(response, errors[0], "error")
    else:
        if existing_review is not None:
            set_flash(response, "Review updated!", "success")
        else:
            set_flash(response, "Review submitted!", "success")

    return response


# ---------------------------------------------------------------------------
# Delete a review
# ---------------------------------------------------------------------------


@router.post("/recipes/{recipe_id}/review/delete")
def delete_review(
    request: Request,
    recipe_id: int,
    db: Session = Depends(get_db),
    user=Depends(get_current_user),
):
    """Delete the current user's review on a recipe."""
    existing_review = review_service.get_user_review(db, recipe_id=recipe_id, user_id=user.id)
    if existing_review is None:
        raise HTTPException(status_code=404, detail="Review not found")

    deleted = review_service.delete_review(
        db,
        review_id=existing_review.id,
        user_id=user.id,
        is_admin=user.is_admin,
    )

    response = RedirectResponse(
        url=f"/recipes/{recipe_id}",
        status_code=status.HTTP_303_SEE_OTHER,
    )

    if deleted:
        set_flash(response, "Review deleted.", "success")
    else:
        set_flash(response, "Could not delete review.", "error")

    return response
