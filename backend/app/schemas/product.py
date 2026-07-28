from decimal import Decimal
from datetime import datetime
from typing import List, Dict, Any, Optional
from pydantic import BaseModel, ConfigDict, Field
from app.schemas.category import CategoryResponse
from app.schemas.room import RoomResponse

class ProductImageResponse(BaseModel):
    id: int
    image_url: str
    is_primary: bool
    display_order: int

    model_config = ConfigDict(from_attributes=True)

class ProductBase(BaseModel):
    name: str
    slug: str
    description: Optional[str] = None
    price: Decimal
    original_price: Optional[Decimal] = None
    category_id: Optional[int] = None
    sub_category: Optional[str] = None
    in_stock: bool = True
    is_featured: bool = False
    is_best_seller: bool = False
    rating: float = 5.0
    dimensions: Optional[str] = None
    material: Optional[str] = None
    color: Optional[str] = None
    specs: Optional[Dict[str, Any]] = None

class ProductResponse(ProductBase):
    id: int
    created_at: datetime
    updated_at: datetime

    category: Optional[CategoryResponse] = None
    rooms: List[RoomResponse] = []
    images: List[ProductImageResponse] = []
    
    # Backwards compatible flat fields for UI rendering convenience
    category_name: Optional[str] = None
    category_slug: Optional[str] = None
    room_slugs: List[str] = []
    primary_image_url: str = ""

    model_config = ConfigDict(from_attributes=True)

    @classmethod
    def from_orm_model(cls, product) -> "ProductResponse":
        img_url = product.primary_image_url
        cat_name = product.category.name if product.category else None
        cat_slug = product.category.slug if product.category else None
        r_slugs = [r.slug for r in product.rooms] if product.rooms else []

        return cls(
            id=product.id,
            name=product.name,
            slug=product.slug,
            description=product.description,
            price=product.price,
            original_price=product.original_price,
            category_id=product.category_id,
            sub_category=product.sub_category,
            in_stock=product.in_stock,
            is_featured=product.is_featured,
            is_best_seller=product.is_best_seller,
            rating=product.rating,
            dimensions=product.dimensions,
            material=product.material,
            color=product.color,
            specs=product.specs,
            created_at=product.created_at,
            updated_at=product.updated_at,
            category=CategoryResponse.model_validate(product.category) if product.category else None,
            rooms=[RoomResponse.model_validate(r) for r in product.rooms] if product.rooms else [],
            images=[ProductImageResponse.model_validate(img) for img in product.images] if product.images else [],
            category_name=cat_name,
            category_slug=cat_slug,
            room_slugs=r_slugs,
            primary_image_url=img_url
        )

class ProductListResponse(BaseModel):
    items: List[ProductResponse]
    total_items: int
    page: int
    limit: int
    total_pages: int

class ProductQueryParams(BaseModel):
    page: int = Field(default=1, ge=1)
    limit: int = Field(default=12, ge=1, le=100)
    category: Optional[str] = None
    room: Optional[str] = None
    sub_category: Optional[str] = None
    search: Optional[str] = None
    sort: Optional[str] = None  # price_asc, price_desc, name, newest
    featured: Optional[bool] = None
    best_seller: Optional[bool] = None
    in_stock: Optional[bool] = None
