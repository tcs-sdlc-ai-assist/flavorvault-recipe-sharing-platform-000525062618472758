"""Admin router — dashboard, tag management, user/review moderation."""

import logging
from pathlib import Path

from fastapi import APIRouter, Depends, Form, Request
from fastapi.responses import RedirectResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session

from database import get_db
from flash import get_flash, set_flash
from models.user import User
from security import verify_token
from services import admin_service, tag_service

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/admin", tags=["admin"])

_templates_dir = Path(__file__).resolve().parent.parent / "templates"
templates = Jinja2Templates(directory=str(_templates_dir))


# ---------------------------------------------------------------------------
# Local dependency: redirect non-admin users instead of raising 403
# ---------------------------------------------------------------------------


def require_admin_or_redirect(
    request: Request,
    db: Session = Depends(get_db),
) -> User:
    """Return the current user if they are an admin.

    Non-authenticated users are redirected to ``/login``.
    Authenticated non-admin users are redirected to ``/recipes``.
    Because a dependency cannot return a ``RedirectResponse`` directly,
    we raise an ``_AdminRedirectException`` that the router catches.
    """
    token: str | None = request.cookies.get("access_token")
    if token is None:
        raise _AdminRedirectException("/login")

    payload = verify_token(token)
    if payload is None:
        raise _AdminRedirectException("/login")

    user_id_str: str | None = payload.get("sub")
    if user_id_str is None:
        raise _AdminRedirectException("/login")

    user: User | None = db.query(User).filter(User.id == int(user_id_str)).first()
    if user is None:
        raise _AdminRedirectException("/login")

    if not user.is_admin:
        raise _AdminRedirectException("/recipes")

    return user


class _AdminRedirectException(Exception):
    """Raised by the admin dependency to signal a redirect."""

    def __init__(self, location: str) -> None:
        self.location = location
        super().__init__(location)


def _redirect(location: str) -> RedirectResponse:
    return RedirectResponse(url=location, status_code=303)


# ---------------------------------------------------------------------------
# Routes
# ---------------------------------------------------------------------------


@router.get("/dashboard")
def admin_dashboard(
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_admin_or_redirect),
):
    """Render the admin dashboard with stats, recent reviews, tags, and users."""
    stats = admin_service.get_dashboard_stats(db)
    recent_reviews = admin_service.list_recent_reviews(db)
    all_tags = tag_service.get_all_tags(db)
    all_users = admin_service.list_users(db)

    flash = get_flash(request)

    return templates.TemplateResponse(
        request,
        "admin/dashboard.html",
        context={
            "user": current_user,
            "stats": stats,
            "recent_reviews": recent_reviews,
            "tags": all_tags,
            "users": all_users,
            "flash": flash,
        },
    )


@router.post("/tag")
def admin_create_tag(
    request: Request,
    name: str = Form(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_admin_or_redirect),
) -> RedirectResponse:
    """Create a new tag and redirect back to the dashboard."""
    tag, error = tag_service.create_tag(db, name)
    response = _redirect("/admin/dashboard")
    if error:
        set_flash(response, error, "error")
    else:
        set_flash(response, f"Tag '{tag.name}' created.", "success")
    return response


@router.post("/tag/{tag_id}/edit")
def admin_edit_tag(
    request: Request,
    tag_id: int,
    name: str = Form(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_admin_or_redirect),
) -> RedirectResponse:
    """Rename an existing tag and redirect back to the dashboard."""
    tag, error = tag_service.edit_tag(db, tag_id, name)
    response = _redirect("/admin/dashboard")
    if error:
        set_flash(response, error, "error")
    else:
        set_flash(response, f"Tag renamed to '{tag.name}'.", "success")
    return response


@router.post("/tag/{tag_id}/delete")
def admin_delete_tag(
    request: Request,
    tag_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_admin_or_redirect),
) -> RedirectResponse:
    """Delete a tag and redirect back to the dashboard."""
    success = tag_service.delete_tag(db, tag_id)
    response = _redirect("/admin/dashboard")
    if success:
        set_flash(response, "Tag deleted.", "success")
    else:
        set_flash(response, "Tag not found.", "error")
    return response


@router.post("/user/{user_id}/delete")
def admin_delete_user(
    request: Request,
    user_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_admin_or_redirect),
) -> RedirectResponse:
    """Delete a user account and redirect back to the dashboard."""
    success, error = admin_service.delete_user(db, user_id, current_user.id)
    response = _redirect("/admin/dashboard")
    if success:
        set_flash(response, "User deleted.", "success")
    else:
        set_flash(response, error or "Failed to delete user.", "error")
    return response


@router.post("/review/{review_id}/delete")
def admin_delete_review(
    request: Request,
    review_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_admin_or_redirect),
) -> RedirectResponse:
    """Delete a review (admin moderation) and redirect back to the dashboard."""
    success = admin_service.delete_review_admin(db, review_id)
    response = _redirect("/admin/dashboard")
    if success:
        set_flash(response, "Review deleted.", "success")
    else:
        set_flash(response, "Review not found.", "error")
    return response
