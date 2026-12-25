from typing import Annotated, Literal

from fastapi import APIRouter, Depends, HTTPException, Query, Request, Response
from sqlalchemy.exc import DBAPIError, IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.auth import require_admin_key
from app.core.database import get_db
from app.services import excel_service
from app.services.excel_file import MAX_FILE_BYTES, TOO_LARGE, ExcelFileError

router = APIRouter(
    prefix="/api/products/admin/excel",
    tags=["Products Excel"],
    dependencies=[Depends(require_admin_key)],
)

XLSX = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
STALE = "File hoặc dữ liệu trên website đã thay đổi so với lúc xem trước nên chưa ghi gì cả. Hãy xem trước lại."
Action = Literal["import", "delete"]


async def uploaded_file(request: Request, _=Depends(require_admin_key)) -> bytes:
    """The request body is the .xlsx itself; stop reading as soon as it is too large."""
    content = bytearray()
    async for chunk in request.stream():
        content += chunk
        if len(content) > MAX_FILE_BYTES:
            raise HTTPException(status_code=413, detail=TOO_LARGE)
    return bytes(content)


Upload = Annotated[bytes, Depends(uploaded_file)]
Db = Annotated[AsyncSession, Depends(get_db)]


def file_error(exc: ExcelFileError):
    return HTTPException(status_code=exc.status_code, detail=str(exc))


@router.get("/template")
async def download_template(db: Db):
    return Response(await excel_service.template(db), media_type=XLSX)


@router.get("/export")
async def export_products(db: Db):
    return Response(await excel_service.export(db), media_type=XLSX)


@router.post("/delete/export")
async def export_products_to_delete(content: Upload, db: Db):
    try:
        return Response(await excel_service.export_matched(db, content), media_type=XLSX)
    except ExcelFileError as exc:
        raise file_error(exc) from exc


@router.post("/{action}/preview")
async def preview(action: Action, content: Upload, db: Db):
    try:
        return await excel_service.preview(db, content, action == "delete")
    except ExcelFileError as exc:
        raise file_error(exc) from exc


@router.post("/{action}/apply")
async def apply(
    action: Action,
    content: Upload,
    db: Db,
    fingerprint: str = Query(pattern="^[0-9a-f]{64}$"),
):
    try:
        return await excel_service.apply_plan(db, content, action == "delete", fingerprint)
    except ExcelFileError as exc:
        raise file_error(exc) from exc
    except (excel_service.StalePlanError, IntegrityError) as exc:
        raise HTTPException(status_code=409, detail=STALE) from exc
    except DBAPIError as exc:
        raise HTTPException(
            status_code=503,
            detail="Cơ sở dữ liệu đang bận nên chưa ghi gì cả. Hãy thử lại sau ít phút.",
        ) from exc
