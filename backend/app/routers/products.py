from typing import Annotated, Literal

from fastapi import APIRouter, Depends, HTTPException, Path, Query, status
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.schemas.product import (
    MAX_ID,
    ProductAdminListResponse,
    ProductAdminResponse,
    ProductResponse,
    ProductListResponse,
    ProductQueryParams,
    ProductCreate,
    ProductUpdate,
)
from app.core.auth import require_admin_key
from app.services.product_service import InTrashError, ProductService

router = APIRouter(prefix="/api/products", tags=["Products"])

ProductId = Annotated[int, Path(le=MAX_ID)]
MAX_PAGE = 1_000_000

def service_error(exc):
    if isinstance(exc, InTrashError):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail={"code": "in_trash", "message": str(exc), "products": exc.products},
        ) from exc
    if isinstance(exc, IntegrityError):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="SKU or slug already exists",
        ) from exc
    detail = str(exc)
    raise HTTPException(status_code=status.HTTP_409_CONFLICT if "Slug" in detail else status.HTTP_400_BAD_REQUEST, detail=detail)

@router.get("", response_model=ProductListResponse, summary="Retrieve catalog products")
async def get_products(
    page: int = Query(default=1, ge=1, le=MAX_PAGE, description="Page number (1-indexed)"),
    limit: int = Query(default=12, ge=1, le=100, description="Items per page"),
    category: str | None = Query(default=None, max_length=100, description="Category filter (slug or name)"),
    room: str | None = Query(default=None, max_length=100, description="Room filter (slug or name)"),
    sub_category: str | None = Query(default=None, max_length=100, description="Sub category filter"),
    search: str | None = Query(default=None, max_length=100, description="Search term for name/description"),
    sort: Literal["price_asc", "price_desc", "name", "newest"] | None = Query(default=None),
    featured: bool | None = Query(default=None, description="Filter featured products"),
    new_arrival: bool | None = Query(default=None, description="Filter new-arrival products"),
    best_seller: bool | None = Query(default=None, description="Filter best seller products"),
    in_stock: bool | None = Query(default=None, description="Filter in stock products"),
    locale: str = Query(default="vi", alias="lang", pattern="^(vi|en|km)$", description="Product content language"),
    db: AsyncSession = Depends(get_db)
):
    params = ProductQueryParams(
        page=page,
        limit=limit,
        category=category,
        room=room,
        sub_category=sub_category,
        search=search,
        sort=sort,
        featured=featured,
        new_arrival=new_arrival,
        best_seller=best_seller,
        in_stock=in_stock,
        locale=locale
    )

    products, total_items, total_pages = await ProductService.get_products(db, params)

    items = [ProductResponse.from_orm_model(p, locale) for p in products]

    return ProductListResponse(
        items=items,
        total_items=total_items,
        page=page,
        limit=limit,
        total_pages=total_pages
    )


@router.get(
    "/admin",
    response_model=ProductAdminListResponse,
    dependencies=[Depends(require_admin_key)],
    summary="Retrieve products with all translations",
)
async def get_admin_products(
    page: int = Query(default=1, ge=1, le=MAX_PAGE),
    limit: int = Query(default=10, ge=1, le=100),
    category: str | None = Query(default=None, max_length=100),
    room: str | None = Query(default=None, max_length=100),
    search: str | None = Query(default=None, max_length=100),
    show: Literal["current", "visible", "hidden", "trash"] = Query(default="current", alias="status"),
    db: AsyncSession = Depends(get_db),
):
    params = ProductQueryParams(
        page=page,
        limit=limit,
        category=category,
        room=room,
        search=search,
        search_all_languages=True,
        status=show,
    )
    products, total_items, total_pages = await ProductService.get_products(db, params)
    return ProductAdminListResponse(
        items=[ProductAdminResponse.from_orm_model(product) for product in products],
        total_items=total_items,
        page=page,
        limit=limit,
        total_pages=total_pages,
    )

@router.get("/{product_id}", response_model=ProductResponse, summary="Get product details by ID")
async def get_product_by_id(
    product_id: ProductId,
    locale: str = Query(default="vi", alias="lang", pattern="^(vi|en|km)$", description="Product content language"),
    db: AsyncSession = Depends(get_db)
):
    product = await ProductService.get_product_by_id(db, product_id)
    if not product:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Product with ID '{product_id}' not found."
        )

    return ProductResponse.from_orm_model(product, locale)

@router.post("", response_model=ProductAdminResponse, dependencies=[Depends(require_admin_key)], status_code=201)
async def create_product(data: ProductCreate, db: AsyncSession = Depends(get_db)):
    try: return ProductAdminResponse.from_orm_model(await ProductService.create_product(db, data))
    except (IntegrityError, InTrashError, ValueError) as exc: service_error(exc)

@router.patch("/{product_id}", response_model=ProductAdminResponse, dependencies=[Depends(require_admin_key)])
async def update_product(product_id: ProductId, data: ProductUpdate, db: AsyncSession = Depends(get_db)):
    try:
        product = await ProductService.update_product(db, product_id, data)
        if not product: raise HTTPException(status_code=404, detail="Product not found")
        return ProductAdminResponse.from_orm_model(product)
    except (IntegrityError, InTrashError, ValueError) as exc: service_error(exc)

@router.delete("/{product_id}", status_code=204, dependencies=[Depends(require_admin_key)], summary="Move a product to the trash")
async def delete_product(product_id: ProductId, db: AsyncSession = Depends(get_db)):
    if not await ProductService.trash_product(db, product_id): raise HTTPException(status_code=404, detail="Product not found")
