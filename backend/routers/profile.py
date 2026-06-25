"""Profile router — view and edit user profile (server-rendered)."""

import logging
from pathlib import Path
from typing import Optional

from fastapi import APIRouter, Depends, Form, Request
from fastapi.responses import RedirectResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session

from database import get_db
from flash import clear_flash, get_flash, set_flash
from security import get_current_user
from services.profile_service import (
    change_password,
    get_user_favorites,
    get_user_recipes,
    update_profile,
)

logger = logging.getLogger(__name__)

router = APIRouter(tags=["profile"])

TEMPLATES_DIR = Path(__file__).resolve().parent.parent / "templates"
templates = Jinja2Templates(directory=str(TEMPLATES_DIR))


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def _template_response(
    request: Request,
    template_name: str,
    context: dict,
    user: object,
    status_code: int = 200,
):
    """Build a TemplateResponse with flash handling."""
    flash = get_flash(request)
    ctx = {**context, "user": user, "flash": flash}
    response = templates.TemplateResponse(
        request,
        template_name,
        context=ctx,
        status_code=status_code,
    )
    if flash is not None:
        clear_flash(response)
    return response


# ---------------------------------------------------------------------------
# GET /profile
# ---------------------------------------------------------------------------


@router.get("/profile")
def profile_page(
    request: Request,
    tab: Optional[str] = None,
    current_user: object = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Show the user's profile with recipes / favorites tabs."""
    active_tab = tab if tab in ("recipes", "favorites") else "recipes"
    recipes = get_user_recipes(db, current_user.id)
    favorites = get_user_favorites(db, current_user.id)

    return _template_response(
        request,
        "profile/profile.html",
        {
            "active_tab": active_tab,
            "recipes": recipes,
            "favorites": favorites,
        },
        user=current_user,
    )


# ---------------------------------------------------------------------------
# GET /profile/edit
# ---------------------------------------------------------------------------


@router.get("/profile/edit")
def edit_profile_page(
    request: Request,
    current_user: object = Depends(get_current_user),
):
    """Render the profile-edit form pre-filled with current data."""
    return _template_response(
        request,
        "profile/edit.html",
        {},
        user=current_user,
    )


# ---------------------------------------------------------------------------
# POST /profile/edit
# ---------------------------------------------------------------------------


@router.post("/profile/edit")
def edit_profile_submit(
    request: Request,
    display_name: str = Form(...),
    email: str = Form(...),
    current_user: object = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Process the profile-edit form."""
    user, errors = update_profile(
        db=db,
        user_id=current_user.id,
        display_name=display_name,
        email=email,
    )

    if errors:
        return _template_response(
            request,
            "profile/edit.html",
            {
                "errors": errors,
                "display_name": display_name,
                "email": email,
            },
            user=current_user,
            status_code=422,
        )

    redirect = RedirectResponse(url="/profile", status_code=302)
    set_flash(redirect, "Profile updated successfully.", "success")
    return redirect


# ---------------------------------------------------------------------------
# POST /profile/password
# ---------------------------------------------------------------------------


@router.post("/profile/password")
def change_password_submit(
    request: Request,
    current_password: str = Form(...),
    new_password: str = Form(...),
    confirm_password: str = Form(...),
    current_user: object = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Process the password-change form."""
    errors = change_password(
        db=db,
        user_id=current_user.id,
        current_password=current_password,
        new_password=new_password,
        confirm_password=confirm_password,
    )

    if errors:
        return _template_response(
            request,
            "profile/edit.html",
            {"password_errors": errors},
            user=current_user,
            status_code=422,
        )

    redirect = RedirectResponse(url="/profile", status_code=302)
    set_flash(redirect, "Password changed successfully.", "success")
    return redirect
