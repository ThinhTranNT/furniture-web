from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy.exc import DBAPIError, IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession
from starlette.concurrency import run_in_threadpool

from app.core.auth import require_admin_key
from app.core.database import get_db
from app.schemas.product_photo import PhotoAttach, PhotoAttached, PhotoMatches, PhotoNames, PhotoUploaded
from app.services import photo_service
from app.services.photo_file import MAX_PHOTO_BYTES, TOO_LARGE, PhotoFileError
from app.services.photo_storage import StorageError, StorageUnavailable

router = APIRouter(
    prefix="/api/products/admin/photos",
    tags=["Product photos"],
    dependencies=[Depends(require_admin_key)],
)

Db = Annotated[AsyncSession, Depends(get_db)]


async def uploaded_photo(request: Request, _=Depends(require_admin_key)) -> bytes:
    """The request body is the photo itself; stop reading as soon as it is too large."""
    content = bytearray()
    async for chunk in request.stream():
        content += chunk
        if len(content) > MAX_PHOTO_BYTES:
            raise HTTPException(status_code=413, detail=TOO_LARGE)
    return bytes(content)


@router.post("", response_model=PhotoUploaded, status_code=201)
async def upload_photo(content: Annotated[bytes, Depends(uploaded_photo)]):
    try:
        return PhotoUploaded(url=await run_in_threadpool(photo_service.store_photo, content))
    except PhotoFileError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except StorageUnavailable as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    except StorageError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc


@router.post("/match", response_model=PhotoMatches)
async def match_photos(data: PhotoNames, db: Db):
    return {
        "items": await photo_service.match_files(db, data.names),
        "storage_problem": await run_in_threadpool(photo_service.storage_problem),
    }


@router.post("/attach", response_model=PhotoAttached)
async def attach_photos(data: PhotoAttach, db: Db):
    try:
        count = await photo_service.attach_photos(db, data)
    except photo_service.PhotoConflict as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    except (IntegrityError, DBAPIError) as exc:
        raise HTTPException(status_code=409, detail="Sản phẩm đang được sửa ở nơi khác. Hãy thử lại.") from exc
    if count is None:
        raise HTTPException(status_code=404, detail="Sản phẩm không còn tồn tại.")
    return PhotoAttached(image_count=count)
