from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from pydantic import ValidationError
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.auth import require_admin_key
from app.core.config import settings
from app.core.database import get_db
from app.schemas.contact_click import ContactClickCreate, ContactClickReport
from app.services.contact_click_service import ContactClickService, click_limiter

router = APIRouter(prefix="/api/contact-clicks", tags=["Contact clicks"])

MAX_BODY_BYTES = 256


async def read_click(request: Request) -> ContactClickCreate:
    """Read the click from a plain-text body.

    The page sends text/plain so that the browser needs no CORS preflight, which may not finish
    once the visitor has left the page. FastAPI only parses JSON content types, hence the manual read.
    """
    # Browsers always send Origin here. This stops other websites, not a script that fakes the header.
    if request.headers.get("origin") not in {origin.rstrip("/") for origin in settings.cors_origins}:
        raise HTTPException(status_code=403, detail="Origin not allowed")
    body = b""
    async for chunk in request.stream():
        body += chunk
        if len(body) > MAX_BODY_BYTES:
            raise HTTPException(status_code=413, detail="Body too large")
    try:
        return ContactClickCreate.model_validate_json(body)
    except ValidationError as exc:
        raise HTTPException(status_code=422, detail="Invalid click") from exc


@router.post("", status_code=204, summary="Count one click on a contact button")
async def count_click(click: ContactClickCreate = Depends(read_click), db: AsyncSession = Depends(get_db)):
    if not await ContactClickService.product_exists(db, click.product_id):
        raise HTTPException(status_code=404, detail="Product not found")
    if not click_limiter.allow(click.product_id):
        raise HTTPException(status_code=429, detail="Too many clicks")
    try:
        counted = await ContactClickService.add(db, click)
    except IntegrityError as exc:  # The product was deleted after the check above.
        raise HTTPException(status_code=404, detail="Product not found") from exc
    if not counted:
        raise HTTPException(status_code=429, detail="Daily limit reached")


@router.get(
    "/admin",
    response_model=ContactClickReport,
    dependencies=[Depends(require_admin_key)],
    summary="Products ranked by contact clicks",
)
async def get_report(days: Literal["7", "30", "90"] = Query(default="7"), db: AsyncSession = Depends(get_db)):
    return await ContactClickService.report(db, int(days))
