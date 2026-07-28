from typing import List
from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.schemas.room import RoomResponse
from app.services.product_service import ProductService

router = APIRouter(prefix="/api/rooms", tags=["Rooms"])

@router.get("", response_model=List[RoomResponse], summary="Retrieve all rooms")
async def get_rooms(db: AsyncSession = Depends(get_db)):
    rooms = await ProductService.get_rooms(db)
    return [RoomResponse.model_validate(r) for r in rooms]
