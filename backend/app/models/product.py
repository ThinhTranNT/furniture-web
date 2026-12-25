from decimal import Decimal
from datetime import datetime, timezone
from typing import TYPE_CHECKING, List, Dict, Any
from sqlalchemy import String, Text, Numeric, Boolean, Float, DateTime, Integer, ForeignKey, false
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.types import JSON
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.models.base import Base

if TYPE_CHECKING:
    from app.models.category import Category
    from app.models.room import Room
    from app.models.product_image import ProductImage
    from app.models.product_translation import ProductTranslation

class Product(Base):
    __tablename__ = "products"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    sku: Mapped[str | None] = mapped_column(String(100), unique=True, nullable=True)
    name: Mapped[str] = mapped_column(String(255), nullable=False, index=True)
    slug: Mapped[str] = mapped_column(String(255), unique=True, index=True, nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    
    price: Mapped[Decimal] = mapped_column(Numeric(15, 0), nullable=False, index=True)
    original_price: Mapped[Decimal | None] = mapped_column(Numeric(15, 0), nullable=True)
    
    category_id: Mapped[int | None] = mapped_column(
        Integer,
        ForeignKey("categories.id", ondelete="SET NULL"),
        nullable=True,
        index=True
    )
    sub_category: Mapped[str | None] = mapped_column(String(100), nullable=True, index=True)

    in_stock: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False, index=True)
    price_on_request: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    is_new: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False, index=True)
    is_featured: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False, index=True)
    is_best_seller: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False, index=True)
    # Neither kind is shown to visitors; app/models/product_scope.py applies that to every query.
    is_hidden: Mapped[bool] = mapped_column(Boolean, default=False, server_default=false(), nullable=False)
    trashed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True, index=True)
    rating: Mapped[float] = mapped_column(Float, default=5.0, nullable=False)

    dimensions: Mapped[str | None] = mapped_column(String(255), nullable=True)
    material: Mapped[str | None] = mapped_column(Text, nullable=True)
    color: Mapped[str | None] = mapped_column(String(100), nullable=True)

    specs: Mapped[Dict[str, Any] | None] = mapped_column(
        JSONB().with_variant(JSON(), "sqlite"),
        nullable=True
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
        index=True
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
        nullable=False
    )

    # Relationships
    category: Mapped["Category | None"] = relationship("Category", back_populates="products")
    rooms: Mapped[List["Room"]] = relationship(
        "Room",
        secondary="product_rooms",
        back_populates="products"
    )
    images: Mapped[List["ProductImage"]] = relationship(
        "ProductImage",
        back_populates="product",
        cascade="all, delete-orphan",
        order_by="ProductImage.display_order"
    )
    translations: Mapped[List["ProductTranslation"]] = relationship(
        "ProductTranslation",
        back_populates="product",
        cascade="all, delete-orphan",
    )

    @property
    def primary_image_url(self) -> str:
        if self.images:
            for img in self.images:
                if img.is_primary:
                    return img.image_url
            return self.images[0].image_url
        return "https://images.unsplash.com/photo-1555041469-a586c61ea9bc?auto=format&fit=crop&w=800&q=80"
