from secrets import compare_digest

from fastapi import Header, HTTPException, status
from app.core.config import settings

async def require_admin_key(x_admin_key: str | None = Header(default=None)):
    if not settings.ADMIN_API_KEY or not x_admin_key or not compare_digest(x_admin_key, settings.ADMIN_API_KEY):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid admin key")
