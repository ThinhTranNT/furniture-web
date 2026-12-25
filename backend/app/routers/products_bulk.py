from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.exc import DBAPIError, IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.auth import require_admin_key
from app.core.database import get_db
from app.schemas.product_bulk import BulkApply, BulkRequest
from app.services import bulk_service
from app.services.excel_service import StalePlanError

router = APIRouter(
    prefix="/api/products/admin/bulk",
    tags=["Products bulk"],
    dependencies=[Depends(require_admin_key)],
)

STALE = "Các sản phẩm đã chọn vừa thay đổi so với lúc xác nhận nên chưa ghi gì cả. Hãy kiểm tra lại rồi xác nhận lần nữa."
Db = Annotated[AsyncSession, Depends(get_db)]


@router.post("/preview")
async def preview(data: BulkRequest, db: Db):
    try:
        return await bulk_service.preview(db, data)
    except bulk_service.BulkError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.post("/apply")
async def apply(data: BulkApply, db: Db):
    try:
        return await bulk_service.apply(db, data, data.fingerprint)
    except bulk_service.BulkError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except (StalePlanError, IntegrityError) as exc:
        raise HTTPException(status_code=409, detail=STALE) from exc
    except DBAPIError as exc:
        raise HTTPException(
            status_code=503,
            detail="Cơ sở dữ liệu đang bận nên chưa ghi gì cả. Hãy thử lại sau ít phút.",
        ) from exc
