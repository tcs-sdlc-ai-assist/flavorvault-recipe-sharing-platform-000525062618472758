"""Auth router — registration, login, and logout (server-rendered)."""

import logging
from pathlib import Path
from typing import Optional

from fastapi import APIRouter, Depends, Form, Request
from fastapi.responses import RedirectResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session

from config import settings
from database import get_db
from flash import clear_flash, get_flash, set_flash
from security import create_access_token, get_optional_user
from services.auth_service import authenticate_user, register_user

logger = logging.getLogger(__name__)

router = APIRouter(tags=["auth"])

TEMPLATES_DIR = Path(__file__).resolve().parent.parent / "templates"
templates = Jinja2Templates(directory=str(TEMPLATES_DIR))


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def _template_response(
    request: Request,
    template_name: str,
    context: dict,
    user: object = None,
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
# GET /register
# ---------------------------------------------------------------------------


@router.get("/register")
def register_page(
    request: Request,
    current_user: Optional[object] = Depends(get_optional_user),
):
    """Show the registration form (redirect if already logged in)."""
    if current_user is not None:
        return RedirectResponse(url="/recipes", status_code=302)
    return _template_response(request, "auth/register.html", {}, user=None)


# ---------------------------------------------------------------------------
# POST /register
# ---------------------------------------------------------------------------


@router.post("/register")
def register_submit(
    request: Request,
    display_name: str = Form(...),
    email: str = Form(...),
    username: str = Form(...),
    password: str = Form(...),
    confirm_password: str = Form(...),
    db: Session = Depends(get_db),
    current_user: Optional[object] = Depends(get_optional_user),
):
    """Process the registration form."""
    if current_user is not None:
        return RedirectResponse(url="/recipes", status_code=302)

    user, errors = register_user(
        db=db,
        display_name=display_name,
        email=email,
        username=username,
        password=password,
        confirm_password=confirm_password,
    )

    if errors:
        return _template_response(
            request,
            "auth/register.html",
            {
                "errors": errors,
                "display_name": display_name,
                "email": email,
                "username": username,
            },
            user=None,
            status_code=422,
        )

    redirect = RedirectResponse(url="/login", status_code=302)
    set_flash(redirect, "Registration successful! Please log in.", "success")
    return redirect


# ---------------------------------------------------------------------------
# GET /login
# ---------------------------------------------------------------------------


@router.get("/login")
def login_page(
    request: Request,
    current_user: Optional[object] = Depends(get_optional_user),
):
    """Show the login form (redirect if already logged in)."""
    if current_user is not None:
        return RedirectResponse(url="/recipes", status_code=302)
    return _template_response(request, "auth/login.html", {}, user=None)


# ---------------------------------------------------------------------------
# POST /login
# ---------------------------------------------------------------------------


@router.post("/login")
def login_submit(
    request: Request,
    username: str = Form(...),
    password: str = Form(...),
    db: Session = Depends(get_db),
    current_user: Optional[object] = Depends(get_optional_user),
):
    """Authenticate the user and set the JWT cookie."""
    if current_user is not None:
        return RedirectResponse(url="/recipes", status_code=302)

    user = authenticate_user(db=db, username=username, password=password)

    if user is None:
        return _template_response(
            request,
            "auth/login.html",
            {
                "errors": ["Invalid username or password."],
                "username": username,
            },
            user=None,
            status_code=401,
        )

    token = create_access_token(data={"sub": str(user.id)})
    redirect = RedirectResponse(url="/recipes", status_code=302)
    redirect.set_cookie(
        key="access_token",
        value=token,
        httponly=True,
        samesite="lax",
        max_age=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
    )
    return redirect


# ---------------------------------------------------------------------------
# POST /logout
# ---------------------------------------------------------------------------


@router.post("/logout")
def logout(request: Request) -> RedirectResponse:
    """Clear the auth cookie and redirect to login."""
    redirect = RedirectResponse(url="/login", status_code=302)
    redirect.delete_cookie(key="access_token")
    set_flash(redirect, "Logged out successfully.", "success")
    return redirect
