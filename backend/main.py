"""FlavorVault — FastAPI application entry point."""

import logging
from contextlib import asynccontextmanager
from pathlib import Path

import uvicorn
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

from config import settings
from database import SessionLocal, create_tables
from routers.admin import _AdminRedirectException, router as admin_router
from routers.auth import router as auth_router
from routers.profile import router as profile_router
from routers.recipes import router as recipes_router
from routers.reviews import router as reviews_router
from seed import seed_database

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Lifespan
# ---------------------------------------------------------------------------

_BASE_DIR = Path(__file__).resolve().parent


@asynccontextmanager
async def _lifespan(app: FastAPI):  # noqa: ARG001
    """Startup / shutdown lifecycle hook."""
    # --- startup ---
    create_tables()
    logger.info("Database tables created / verified.")

    if settings.SEED_ON_STARTUP:
        db = SessionLocal()
        try:
            seed_database(db)
        finally:
            db.close()

    yield
    # --- shutdown (nothing to tear down for sync SQLite) ---


# ---------------------------------------------------------------------------
# Application
# ---------------------------------------------------------------------------

app = FastAPI(
    title="FlavorVault",
    version="1.0.0",
    description="A community recipe-sharing platform.",
    lifespan=_lifespan,
)

# Static files
app.mount(
    "/static",
    StaticFiles(directory=str(_BASE_DIR / "static")),
    name="static",
)

# Templates (used only for the custom 404 handler in this module)
_TEMPLATES_DIR = _BASE_DIR / "templates"
templates = Jinja2Templates(directory=str(_TEMPLATES_DIR))

# ---------------------------------------------------------------------------
# Routers
# ---------------------------------------------------------------------------
# auth, profile, recipes, reviews — no prefix on APIRouter, include bare.
# admin — already has prefix="/admin" on its APIRouter, include WITHOUT prefix.

app.include_router(auth_router)
app.include_router(profile_router)
app.include_router(recipes_router)
app.include_router(reviews_router)
app.include_router(admin_router)

# ---------------------------------------------------------------------------
# Root redirect & health
# ---------------------------------------------------------------------------


@app.get("/", include_in_schema=False)
def root_redirect() -> RedirectResponse:
    """Redirect the bare root to the recipes listing."""
    return RedirectResponse(url="/recipes", status_code=302)


@app.get("/health", tags=["health"])
def health_check() -> dict:
    """Lightweight health probe — no DB dependency."""
    return {"status": "ok"}


# ---------------------------------------------------------------------------
# Custom 404 handler
# ---------------------------------------------------------------------------


@app.exception_handler(404)
async def not_found_handler(request: Request, exc: Exception):  # noqa: ARG001
    """Render a friendly 404 page."""
    return templates.TemplateResponse(
        request,
        "404.html",
        context={"user": None},
        status_code=404,
    )


@app.exception_handler(_AdminRedirectException)
async def admin_redirect_handler(request: Request, exc: _AdminRedirectException):  # noqa: ARG001
    """Redirect non-admin users instead of returning a 500."""
    return RedirectResponse(url=exc.location, status_code=303)


# ---------------------------------------------------------------------------
# Run
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)
