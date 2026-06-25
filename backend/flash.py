"""Flash-message utility backed by a signed cookie (itsdangerous)."""

import json
import logging
from typing import Optional

from fastapi import Request
from fastapi.responses import Response
from itsdangerous import BadSignature, URLSafeSerializer

from config import settings

logger = logging.getLogger(__name__)

_serializer = URLSafeSerializer(settings.SECRET_KEY)

_COOKIE_NAME = "flash_message"


def set_flash(response: Response, message: str, category: str = "info") -> None:
    """Sign and set a flash-message cookie on *response*.

    *category* should be one of ``"success"``, ``"error"``, ``"info"``,
    ``"warning"``.
    """
    payload = json.dumps({"message": message, "category": category})
    signed = _serializer.dumps(payload)
    response.set_cookie(
        key=_COOKIE_NAME,
        value=signed,
        httponly=True,
        samesite="lax",
        max_age=60,
    )


def get_flash(request: Request) -> Optional[dict]:
    """Read and verify the flash cookie.

    Returns ``{"message": ..., "category": ...}`` or ``None`` when no valid
    flash cookie is present.
    """
    raw: str | None = request.cookies.get(_COOKIE_NAME)
    if raw is None:
        return None
    try:
        payload_str: str = _serializer.loads(raw)
        data: dict = json.loads(payload_str)
        return data
    except (BadSignature, json.JSONDecodeError, Exception) as exc:
        logger.warning("Invalid flash cookie discarded: %s", exc)
        return None


def clear_flash(response: Response) -> None:
    """Delete the flash cookie from *response*."""
    response.delete_cookie(key=_COOKIE_NAME)
