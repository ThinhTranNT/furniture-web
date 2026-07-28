from typing import List
from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.schemas.category import CategoryResponse
from app.services.product_service import ProductService

router = APIRouter(prefix="/api/categories", tags=["Categories"])

@router.get("", response_model=List[CategoryResponse], summary="Retrieve all categories")
async def get_categories(db: AsyncSession = Depends(get_db)):
    categories = await ProductService.get_categories(db)
    return [CategoryResponse.model_validate(c) for c in categories]
