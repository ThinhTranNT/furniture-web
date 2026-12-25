from datetime import datetime
from decimal import Decimal
from typing import Annotated, Any, Dict, List, Literal, Optional

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    TypeAdapter,
    ValidationError,
    field_validator,
    model_validator,
)

from app.schemas.category import CategoryResponse
from app.schemas.room import RoomResponse
from app.core.config import settings


LanguageCode = Literal["vi", "en", "km"]
LANGUAGE_FALLBACKS: dict[str, tuple[str, ...]] = {
    "vi": ("vi",),
    "en": ("en", "vi"),
    "km": ("km", "en", "vi"),
}


MAX_ID = 2_147_483_647  # PostgreSQL INTEGER
RowId = Annotated[int, Field(ge=1, le=MAX_ID)]
# Prices are stored as NUMERIC(15, 0): refuse what would be rounded or overflow.
Price = Annotated[Decimal, Field(ge=0, max_digits=15, decimal_places=0)]

_variant_price = TypeAdapter(Optional[Price])


def check_variant_prices(specs):
    """Variant prices live in free-form specs, so hold them to the main price's rules."""
    variants = specs.get("variants") if specs else None
    for position, variant in enumerate(variants if isinstance(variants, list) else [], start=1):
        for field in ("price", "original_price"):
            if isinstance(variant, dict) and field in variant:
                try:
                    _variant_price.validate_python(variant[field])
                except ValidationError:
                    raise ValueError(f"variant {position}: {field} must be a whole number of at least 0") from None
    return specs


def reject_nul(value):
    """PostgreSQL text and JSONB cannot store NUL characters."""
    if isinstance(value, str) and "\x00" in value:
        raise ValueError("must not contain NUL characters")
    if isinstance(value, dict):
        for key, item in value.items():
            reject_nul(key)
            reject_nul(item)
    elif isinstance(value, list):
        for item in value:
            reject_nul(item)
    return value


def clean_sku(value):
    return value.strip() or None if isinstance(value, str) else value


def public_image_url(value: str) -> str:
    if value.startswith("/media/products/") and settings.MEDIA_PUBLIC_BASE_URL:
        return f"{settings.MEDIA_PUBLIC_BASE_URL.rstrip('/')}{value}"
    return value


class ProductTranslationInput(BaseModel):
    name: Optional[str] = Field(default=None, max_length=255)
    description: Optional[str] = Field(default=None, max_length=20000)
    short_description: Optional[str] = Field(default=None, max_length=1000)
    material: Optional[str] = Field(default=None, max_length=5000)
    color: Optional[str] = Field(default=None, max_length=100)
    dimensions_text: Optional[str] = Field(default=None, max_length=255)
    seo_title: Optional[str] = Field(default=None, max_length=255)
    seo_description: Optional[str] = Field(default=None, max_length=1000)
    specs: Optional[Dict[str, Any]] = None

    @field_validator("name", mode="before")
    @classmethod
    def trim_optional_identifier(cls, value):
        return value.strip() or None if isinstance(value, str) else value


class ProductImageResponse(BaseModel):
    id: int
    image_url: str
    is_primary: bool
    display_order: int

    @field_validator("image_url", mode="before")
    @classmethod
    def use_public_media_url(cls, value):
        return public_image_url(value) if isinstance(value, str) else value

    model_config = ConfigDict(from_attributes=True)


class ProductImageInput(BaseModel):
    image_url: str = Field(pattern=r"^(https://|/media/products/)", max_length=500)
    is_primary: bool = False
    display_order: int = Field(default=0, ge=0, le=MAX_ID)

    @field_validator("image_url", mode="before")
    @classmethod
    def store_own_media_as_path(cls, value):
        """Undo public_image_url so saving an unchanged product keeps the stored path."""
        base = settings.MEDIA_PUBLIC_BASE_URL.rstrip("/")
        if isinstance(value, str) and base and value.startswith(f"{base}/media/products/"):
            return value[len(base):]
        return value


class ProductFields(BaseModel):
    sku: Optional[str] = Field(default=None, max_length=100)
    price: Decimal = Field(ge=0)
    original_price: Optional[Decimal] = Field(default=None, ge=0)
    category_id: Optional[int] = None
    sub_category: Optional[str] = Field(default=None, max_length=100)
    in_stock: bool = True
    price_on_request: bool = False
    is_new: bool = False
    is_featured: bool = False
    is_best_seller: bool = False
    rating: float = Field(default=5.0, ge=0, le=5)


class ProductBase(ProductFields):
    name: str = Field(min_length=1, max_length=255)
    slug: str = Field(min_length=1, max_length=255)
    description: Optional[str] = Field(default=None, max_length=20000)
    dimensions: Optional[str] = Field(default=None, max_length=255)
    material: Optional[str] = Field(default=None, max_length=5000)
    color: Optional[str] = Field(default=None, max_length=100)
    specs: Optional[Dict[str, Any]] = None
    translations: Dict[LanguageCode, ProductTranslationInput] = Field(default_factory=dict)

    @field_validator("name", "slug", mode="before")
    @classmethod
    def trim_required_identifier(cls, value):
        if not isinstance(value, str) or not value.strip():
            raise ValueError("must not be blank")
        return value.strip()


class ProductCreate(ProductBase):
    price: Price
    original_price: Optional[Price] = None
    category_id: Optional[RowId] = None
    room_ids: List[RowId] = Field(default_factory=list, max_length=50)
    images: List[ProductImageInput] = Field(default_factory=list, max_length=50)
    is_hidden: bool = False

    _no_nul = model_validator(mode="before")(reject_nul)
    _clean_sku = field_validator("sku", mode="before")(clean_sku)
    _variant_prices = field_validator("specs")(check_variant_prices)

    @model_validator(mode="after")
    def valid_product(self):
        if sum(image.is_primary for image in self.images) > 1:
            raise ValueError("Only one image can be primary")
        vi = self.translations.get("vi")
        if vi is None:
            vi = ProductTranslationInput(
                name=self.name,
                description=self.description,
                dimensions_text=self.dimensions,
                material=self.material,
                color=self.color,
            )
        else:
            vi = vi.model_copy(update={"name": vi.name or self.name})
        self.translations["vi"] = vi
        return self


class ProductUpdate(BaseModel):
    sku: Optional[str] = Field(default=None, max_length=100)
    name: Optional[str] = Field(default=None, min_length=1, max_length=255)
    slug: Optional[str] = Field(default=None, min_length=1, max_length=255)
    description: Optional[str] = Field(default=None, max_length=20000)
    price: Optional[Price] = None
    original_price: Optional[Price] = None
    category_id: Optional[RowId] = None
    sub_category: Optional[str] = Field(default=None, max_length=100)
    room_ids: Optional[List[RowId]] = Field(default=None, max_length=50)
    images: Optional[List[ProductImageInput]] = Field(default=None, max_length=50)
    in_stock: Optional[bool] = None
    price_on_request: Optional[bool] = None
    is_new: Optional[bool] = None
    is_featured: Optional[bool] = None
    is_best_seller: Optional[bool] = None
    is_hidden: Optional[bool] = None
    rating: Optional[float] = Field(default=None, ge=0, le=5)
    dimensions: Optional[str] = Field(default=None, max_length=255)
    material: Optional[str] = Field(default=None, max_length=5000)
    color: Optional[str] = Field(default=None, max_length=100)
    specs: Optional[Dict[str, Any]] = None
    translations: Optional[Dict[LanguageCode, ProductTranslationInput]] = None

    _no_nul = model_validator(mode="before")(reject_nul)
    _clean_sku = field_validator("sku", mode="before")(clean_sku)
    _variant_prices = field_validator("specs")(check_variant_prices)

    @field_validator("name", "slug", mode="before")
    @classmethod
    def trim_updated_identifier(cls, value):
        if not isinstance(value, str) or not value.strip():
            raise ValueError("must not be blank")
        return value.strip()

    @model_validator(mode="after")
    def one_primary(self):
        non_nullable = {
            "price", "in_stock", "price_on_request", "is_new",
            "is_featured", "is_best_seller", "is_hidden", "rating",
        }
        cleared = sorted(
            field for field in non_nullable
            if field in self.model_fields_set and getattr(self, field) is None
        )
        if cleared:
            raise ValueError(f"{', '.join(cleared)} must not be null")
        if self.images and sum(image.is_primary for image in self.images) > 1:
            raise ValueError("Only one image can be primary")
        vi = self.translations.get("vi") if self.translations else None
        if vi:
            if "name" in vi.model_fields_set and vi.name is None:
                raise ValueError("Vietnamese translation name must not be blank")
        return self


class ProductResponse(ProductFields):
    id: int
    name: str
    slug: str
    description: Optional[str] = None
    short_description: Optional[str] = None
    dimensions: Optional[str] = None
    material: Optional[str] = None
    color: Optional[str] = None
    specs: Optional[Dict[str, Any]] = None
    seo_title: Optional[str] = None
    seo_description: Optional[str] = None
    requested_language: LanguageCode
    language_code: LanguageCode
    is_fallback: bool
    created_at: datetime
    updated_at: datetime
    category: Optional[CategoryResponse] = None
    rooms: List[RoomResponse] = Field(default_factory=list)
    images: List[ProductImageResponse] = Field(default_factory=list)
    category_name: Optional[str] = None
    category_slug: Optional[str] = None
    room_slugs: List[str] = Field(default_factory=list)
    primary_image_url: str = ""

    model_config = ConfigDict(from_attributes=True)

    @classmethod
    def from_orm_model(
        cls,
        product,
        locale: str = "vi",
        redact_price_on_request: bool = True,
    ) -> "ProductResponse":
        requested = locale if locale in LANGUAGE_FALLBACKS else "vi"
        by_language = {item.language_code: item for item in product.translations}
        candidates = [
            by_language[code]
            for code in LANGUAGE_FALLBACKS[requested]
            if code in by_language
        ]
        selected = next((item for item in candidates if item.name and item.name.strip()), None)

        def localized(field: str, legacy=None):
            for translation in candidates:
                value = getattr(translation, field)
                if value is not None and (not isinstance(value, str) or value.strip()):
                    return value
            return None

        specs = dict(product.specs or {})
        variant_names: dict[str, str] = {}
        for translation in reversed(candidates):
            if translation.specs:
                specs.update({
                    key: value
                    for key, value in translation.specs.items()
                    if key not in {"variant_names", "variants"}
                })
                names = translation.specs.get("variant_names")
                if isinstance(names, dict):
                    variant_names.update({
                        str(code): name
                        for code, name in names.items()
                        if isinstance(name, str) and name.strip()
                    })
        if isinstance(specs.get("variants"), list):
            variants = []
            for raw_variant in specs["variants"]:
                if not isinstance(raw_variant, dict):
                    continue
                code = str(raw_variant.get("code") or "")
                variant = {
                    key: raw_variant[key]
                    for key in ("code", "price", "original_price")
                    if key in raw_variant
                }
                variant["name"] = variant_names.get(code) or code
                variants.append(variant)
            specs["variants"] = variants
        hide_price = redact_price_on_request and product.price_on_request
        if hide_price and isinstance(specs.get("variants"), list):
            specs["variants"] = [
                {key: value for key, value in variant.items() if key not in {"price", "original_price"}}
                if isinstance(variant, dict) else variant
                for variant in specs["variants"]
            ]

        # One incomplete row must not take the whole catalogue down.
        name = localized("name") or product.name

        return cls(
            id=product.id,
            name=name,
            slug=product.slug,
            description=localized("description"),
            short_description=localized("short_description"),
            price=0 if hide_price else product.price,
            sku=product.sku,
            original_price=None if hide_price else product.original_price,
            category_id=product.category_id,
            sub_category=product.sub_category,
            in_stock=product.in_stock,
            price_on_request=product.price_on_request,
            is_new=product.is_new,
            is_featured=product.is_featured,
            is_best_seller=product.is_best_seller,
            rating=product.rating,
            dimensions=localized("dimensions_text"),
            material=localized("material"),
            color=localized("color"),
            specs=specs,
            seo_title=localized("seo_title"),
            seo_description=localized("seo_description"),
            requested_language=requested,
            language_code=selected.language_code if selected else "vi",
            is_fallback=bool(selected and selected.language_code != requested),
            created_at=product.created_at,
            updated_at=product.updated_at,
            category=CategoryResponse.model_validate(product.category) if product.category else None,
            rooms=[RoomResponse.model_validate(room) for room in product.rooms],
            images=[ProductImageResponse.model_validate(image) for image in product.images],
            category_name=product.category.name if product.category else None,
            category_slug=product.category.slug if product.category else None,
            room_slugs=[room.slug for room in product.rooms],
            primary_image_url=public_image_url(product.primary_image_url),
        )


class ProductAdminResponse(ProductResponse):
    translations: Dict[LanguageCode, ProductTranslationInput]
    is_hidden: bool
    trashed_at: Optional[datetime] = None

    @classmethod
    def from_orm_model(cls, product) -> "ProductAdminResponse":
        public = ProductResponse.from_orm_model(
            product,
            "vi",
            redact_price_on_request=False,
        ).model_dump()
        public["specs"] = {
            key: value
            for key, value in (product.specs or {}).items()
            if key not in {"Bảo hành", "warranty"}
        }
        translations = {
            item.language_code: ProductTranslationInput(
                name=item.name,
                description=item.description,
                short_description=item.short_description,
                material=item.material,
                color=item.color,
                dimensions_text=item.dimensions_text,
                seo_title=item.seo_title,
                seo_description=item.seo_description,
                specs=item.specs,
            )
            for item in product.translations
        }
        return cls(
            **public, translations=translations, is_hidden=product.is_hidden, trashed_at=product.trashed_at,
        )


class ProductListResponse(BaseModel):
    items: List[ProductResponse]
    total_items: int
    page: int
    limit: int
    total_pages: int


class ProductAdminListResponse(BaseModel):
    items: List[ProductAdminResponse]
    total_items: int
    page: int
    limit: int
    total_pages: int


class ProductQueryParams(BaseModel):
    page: int = Field(default=1, ge=1)
    limit: int = Field(default=12, ge=1, le=100)
    category: Optional[str] = Field(default=None, max_length=100)
    room: Optional[str] = Field(default=None, max_length=100)
    sub_category: Optional[str] = Field(default=None, max_length=100)
    search: Optional[str] = Field(default=None, max_length=100)
    sort: Optional[Literal["price_asc", "price_desc", "name", "newest"]] = None
    featured: Optional[bool] = None
    new_arrival: Optional[bool] = None
    best_seller: Optional[bool] = None
    in_stock: Optional[bool] = None
    locale: LanguageCode = "vi"
    search_all_languages: bool = False
    # Admin only; None is what visitors see.
    status: Optional[Literal["current", "visible", "hidden", "trash"]] = None
