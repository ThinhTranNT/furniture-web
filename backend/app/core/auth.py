from secrets import compare_digest

from fastapi import Header, HTTPException, status
from app.core.config import settings

async def require_admin_key(x_admin_key: str | None = Header(default=None)):
    try:
        expected = settings.admin_api_key
    except (OSError, ValueError):
        expected = ""
    if not expected or not x_admin_key or not compare_digest(
        # Headers arrive as latin-1 text; compare bytes so a non-ASCII key is refused instead of crashing.
        x_admin_key.encode("latin-1", "replace"),
        expected.encode("utf-8"),
    ):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid admin key")
