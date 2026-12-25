import math
import unicodedata
from datetime import datetime, timezone
from typing import Tuple, List
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from sqlalchemy import and_, case, func, or_, desc, asc
from sqlalchemy.orm import selectinload

from app.models.product import Product
from app.models.product_scope import CURRENT, EVERY, TRASH
from app.models.category import Category
from app.models.room import Room
from app.models.product_room import ProductRoom
from app.models.product_image import ProductImage
from app.models.product_translation import ProductTranslation
from app.schemas.product import (
    LANGUAGE_FALLBACKS,
    ProductQueryParams,
    ProductCreate,
    ProductTranslationInput,
    ProductUpdate,
)

# Vietnamese letters and the plain letters people type without a Vietnamese keyboard.
# PostgreSQL translate() needs no extension or migration, unlike unaccent().
_ACCENTED = "".join(
    letter + letter.upper()
    for letter in "àáảãạăằắẳẵặâầấẩẫậèéẻẽẹêềếểễệìíỉĩịòóỏõọôồốổỗộơờớởỡợùúủũụưừứửữựỳýỷỹỵđ"
)
_PLAIN = "".join(
    "d" if letter in "đĐ" else unicodedata.normalize("NFD", letter)[0].lower()
    for letter in _ACCENTED
)


def fold_accents(value: str) -> str:
    return value.lower().translate(str.maketrans(_ACCENTED, _PLAIN))


class InTrashError(Exception):
    """The SKU or slug belongs to a trashed product, which the owner may want back."""

    def __init__(self, message: str, products):
        super().__init__(message)
        self.products = list({item.id: {"id": item.id, "name": item.name} for item in products}.values())


async def check_not_in_trash(db: AsyncSession, sku: str | None = None, slug: str | None = None):
    """Trashed products keep their SKU and slug, so restoring them always works."""
    taken = [condition for condition, value in ((Product.sku == sku, sku), (Product.slug == slug, slug)) if value]
    if not taken:
        return
    found = (await db.execute(
        select(Product.id, Product.name, Product.sku, Product.slug)
        .where(or_(*taken)).order_by(Product.id).execution_options(**TRASH)
    )).all()
    parts = [
        f"{label} “{value}” đang thuộc sản phẩm “{item.name}” (ID {item.id}) trong Thùng rác."
        for item in found
        for label, value, current in (("SKU", sku, item.sku), ("Slug", slug, item.slug))
        if value and value == current
    ]
    if parts:
        raise InTrashError(" ".join(parts) + " Hãy khôi phục sản phẩm đó, hoặc dùng SKU/slug khác.", found)


class ProductService:
    @staticmethod
    def _normalize_product_specs(specs):
        if not isinstance(specs, dict):
            return specs, {}
        updated = dict(specs)
        localized = {}
        if "warranty" in updated:
            localized["warranty"] = updated.pop("warranty")
        elif "Bảo hành" in updated:
            localized["warranty"] = updated.pop("Bảo hành")
        if not isinstance(specs.get("variants"), list):
            return updated, localized
        variants = []
        names = {}
        assigned = set()
        for position, raw_variant in enumerate(specs["variants"], start=1):
            if not isinstance(raw_variant, dict):
                continue
            raw_code = raw_variant.get("code")
            # Names are looked up by text, so a numeric code must keep its value.
            code = str(raw_code).strip() if isinstance(raw_code, (str, int)) else ""
            if not code or code in assigned:
                code = f"v{position}"
                suffix = 2
                while code in assigned:
                    code = f"v{position}_{suffix}"
                    suffix += 1
            assigned.add(code)
            name = raw_variant.get("variant_name")
            if isinstance(name, str) and name.strip():
                names[code] = name.strip()
            variant = {key: value for key, value in raw_variant.items() if key != "variant_name"}
            variants.append({**variant, "code": code})
        updated["variants"] = variants
        if names:
            localized["variant_names"] = names
        return updated, localized

    @staticmethod
    def _with_localized_specs(content, localized, fallback_specs=None):
        specs = dict(
            (content.specs or {})
            if "specs" in content.model_fields_set
            else (fallback_specs or {})
        )
        for key, value in localized.items():
            if key == "variant_names":
                existing = specs.get(key)
                specs[key] = {
                    **value,
                    **(existing if isinstance(existing, dict) else {}),
                }
            else:
                specs.setdefault(key, value)
        return content.model_copy(update={"specs": specs})

    @staticmethod
    def _legacy_translation(data) -> ProductTranslationInput:
        return ProductTranslationInput(
            name=data.name,
            description=data.description,
            material=data.material,
            color=data.color,
            dimensions_text=data.dimensions,
        )

    @staticmethod
    def _apply_translations(product, translations):
        existing = {item.language_code: item for item in product.translations}
        for language_code, content in translations.items():
            values = content.model_dump(exclude_unset=True)
            if not values:
                continue
            if "name" in values:
                values["name"] = (values["name"] or "").strip() or None
            if isinstance(values.get("specs"), dict) and "Bảo hành" in values["specs"]:
                values["specs"] = dict(values["specs"])
                values["specs"].setdefault("warranty", values["specs"]["Bảo hành"])
                del values["specs"]["Bảo hành"]
            translation = existing.get(language_code)
            if language_code == "vi":
                if values.get("name") is None and "name" in values:
                    raise ValueError("Vietnamese translation name must not be blank")
                if translation is None:
                    values.setdefault("name", product.name.strip())
            is_empty = not any(value not in (None, "", {}) for value in values.values())
            is_full_clear = content.model_fields_set == set(ProductTranslationInput.model_fields)
            if language_code != "vi" and translation and is_empty and is_full_clear:
                product.translations.remove(translation)
            elif translation is None and not is_empty:
                translation = ProductTranslation(
                    language_code=language_code,
                    **values,
                )
                product.translations.append(translation)
                existing[language_code] = translation
            elif translation:
                for key, value in values.items():
                    setattr(translation, key, value)

            legacy_fields = {
                "name": "name", "description": "description", "material": "material",
                "color": "color", "dimensions_text": "dimensions",
            } if language_code == "vi" else {}
            for source, target in legacy_fields.items():
                if source in values:
                    setattr(product, target, values[source])

        vi = existing.get("vi")
        if vi is None or not vi.name or not vi.name.strip():
            raise ValueError("A valid Vietnamese translation is required")

    @staticmethod
    def _sync_legacy_translations(product, values):
        localized_fields = {"name", "description", "material", "color", "dimensions"}
        if not localized_fields.intersection(values):
            return
        current = next((item for item in product.translations if item.language_code == "vi"), None)
        content = ProductTranslationInput(
            name=values.get("name", current.name if current else product.name),
            description=values.get("description", current.description if current else product.description),
            material=values.get("material", current.material if current else product.material),
            color=values.get("color", current.color if current else product.color),
            dimensions_text=values.get("dimensions", current.dimensions_text if current else product.dimensions),
            specs=current.specs if current else None,
        )
        ProductService._apply_translations(product, {"vi": content})

    @staticmethod
    async def _relations(db, category_id, room_ids):
        if category_id is not None:
            if not await db.get(Category, category_id):
                raise ValueError("Category not found")
        rooms = []
        if room_ids is not None:
            rooms = list((await db.execute(select(Room).where(Room.id.in_(room_ids)))).scalars())
            if len(rooms) != len(set(room_ids)):
                raise ValueError("Room not found")
        return rooms

    @staticmethod
    def _images(images):
        result = [
            ProductImage(
                image_url=str(image.image_url),
                is_primary=image.is_primary,
                display_order=image.display_order,
            )
            for image in images
        ]
        if result and not any(image.is_primary for image in result):
            result[0].is_primary = True
        return result

    @staticmethod
    def new_product(data: ProductCreate, rooms) -> Product:
        """Build an unsaved product; the caller has checked the slug and relations."""
        values = data.model_dump(exclude={"room_ids", "images", "translations"})
        values["specs"], localized_specs = ProductService._normalize_product_specs(values.get("specs"))
        product = Product(**values, rooms=rooms, images=ProductService._images(data.images))
        translations = dict(data.translations)
        translations.setdefault("vi", ProductService._legacy_translation(data))
        if localized_specs:
            translations["vi"] = ProductService._with_localized_specs(translations["vi"], localized_specs)
        ProductService._apply_translations(product, translations)
        return product

    @staticmethod
    def change_product(product: Product, data: ProductUpdate, rooms=None):
        """Apply everything but images; the caller has checked the slug and relations."""
        values = data.model_dump(exclude_unset=True, exclude={"room_ids", "images", "translations"})
        localized_specs = {}
        if "specs" in values:
            values["specs"], localized_specs = ProductService._normalize_product_specs(values["specs"])
        if data.room_ids is not None: product.rooms = rooms
        for key, value in values.items(): setattr(product, key, value)
        if data.translations is not None:
            ProductService._apply_translations(product, data.translations)
        else:
            ProductService._sync_legacy_translations(product, values)
        if localized_specs:
            current_vi = next(item for item in product.translations if item.language_code == "vi")
            content = ProductTranslationInput()
            ProductService._apply_translations(product, {
                "vi": ProductService._with_localized_specs(content, localized_specs, current_vi.specs)
            })

    @staticmethod
    async def replace_images(db: AsyncSession, changes):
        """Swap the images of (product, images) pairs without two primaries existing at once."""
        for product, _ in changes:
            for image in product.images:
                image.is_primary = False
        await db.flush()
        for product, images in changes:
            product.images = ProductService._images(images)

    @staticmethod
    async def create_product(db: AsyncSession, data: ProductCreate):
        await check_not_in_trash(db, data.sku, data.slug)
        if await db.scalar(select(Product.id).where(Product.slug == data.slug).execution_options(**EVERY)): raise ValueError("Slug already exists")
        rooms = await ProductService._relations(db, data.category_id, data.room_ids)
        product = ProductService.new_product(data, rooms)
        db.add(product)
        try: await db.commit()
        except Exception: await db.rollback(); raise
        return await ProductService.get_admin_product(db, product.id)

    @staticmethod
    async def update_product(db: AsyncSession, product_id: int, data: ProductUpdate):
        product = await ProductService.get_admin_product(db, product_id)
        if not product: return None
        changed = data.model_fields_set
        await check_not_in_trash(db, data.sku, data.slug)
        if "slug" in changed and data.slug != product.slug and await db.scalar(select(Product.id).where(Product.slug == data.slug, Product.id != product_id).execution_options(**EVERY)):
            raise ValueError("Slug already exists")
        rooms = None
        if "category_id" in changed or data.room_ids is not None:
            category_id = data.category_id if "category_id" in changed else product.category_id
            rooms = await ProductService._relations(db, category_id, data.room_ids)
        ProductService.change_product(product, data, rooms)
        if data.images is not None:
            await ProductService.replace_images(db, [(product, data.images)])
        try: await db.commit()
        except Exception: await db.rollback(); raise
        return await ProductService.get_admin_product(db, product_id)

    @staticmethod
    async def trash_product(db: AsyncSession, product_id: int):
        product = await ProductService.get_admin_product(db, product_id)
        if not product: return False
        product.trashed_at = datetime.now(timezone.utc)
        try: await db.commit()
        except Exception: await db.rollback(); raise
        return True

    @staticmethod
    def matching(params: ProductQueryParams) -> tuple[list, dict]:
        """The conditions and product scope for a list; bulk actions use the same ones."""
        conditions = []
        for relation, model, value in (
            (Product.category.has, Category, params.category),
            (Product.rooms.any, Room, params.room),
        ):
            if value:  # slug or name
                conditions.append(relation(or_(
                    func.lower(model.slug) == value.lower(),
                    func.lower(model.name) == value.lower(),
                )))
        if params.sub_category:
            conditions.append(func.lower(Product.sub_category) == params.sub_category.lower())

        # Filtering by search (name or description)
        if params.search:
            # Every word must match, in any order. Text pasted from macOS can be decomposed (NFD).
            words = unicodedata.normalize("NFC", params.search).replace("\x00", "").split()
            search_languages = (
                LANGUAGE_FALLBACKS
                if params.search_all_languages
                else LANGUAGE_FALLBACKS[params.locale]
            )
            for word in words:
                matches = [
                    ProductTranslation.name.icontains(word, autoescape=True),
                    ProductTranslation.description.icontains(word, autoescape=True),
                ]
                # "ghe" also finds "ghế", but "bàn" must not find "bán". Names only:
                # folded descriptions match almost anything ("ban" would find "bạn").
                if fold_accents(word) == word.lower():
                    matches.append(
                        func.translate(func.lower(ProductTranslation.name), _ACCENTED, _PLAIN)
                        .contains(word.lower(), autoescape=True)
                    )
                search_filter = or_(
                    Product.sku.icontains(word, autoescape=True),
                    Product.translations.any(and_(
                        ProductTranslation.language_code.in_(search_languages),
                        or_(*matches),
                    )),
                )
                conditions.append(search_filter)

        for column, wanted in (
            (Product.is_featured, params.featured),
            (Product.is_new, params.new_arrival),
            (Product.is_best_seller, params.best_seller),
            (Product.in_stock, params.in_stock),
        ):
            if wanted is not None:
                conditions.append(column == wanted)

        if params.status in ("visible", "hidden"):
            conditions.append(Product.is_hidden == (params.status == "hidden"))
        scope = {} if params.status is None else TRASH if params.status == "trash" else CURRENT
        return conditions, scope

    @staticmethod
    async def get_products(
        db: AsyncSession,
        params: ProductQueryParams
    ) -> Tuple[List[Product], int, int]:
        # Base query with eager loading for relational models
        stmt = (
            select(Product)
            .options(
                selectinload(Product.category),
                selectinload(Product.rooms),
                selectinload(Product.images),
                selectinload(Product.translations),
            )
        )
        conditions, scope = ProductService.matching(params)
        stmt = stmt.where(*conditions).execution_options(**scope)
        count_stmt = select(func.count(Product.id)).where(*conditions).execution_options(**scope)

        # Execute total count
        total_result = await db.execute(count_stmt)
        total_items = total_result.scalar_one_or_none() or 0

        # Calculate pagination total_pages
        total_pages = math.ceil(total_items / params.limit) if total_items > 0 else 1

        # Sorting logic. The id tie-breaker keeps equal rows from repeating or vanishing between
        # pages; products shown as "contact us" go last so their position reveals no hidden price.
        no_public_price = case((or_(Product.price_on_request, Product.price == 0), 1), else_=0)
        public_price = case((Product.price_on_request, 0), else_=Product.price)
        if params.sort == "price_asc":
            stmt = stmt.order_by(no_public_price, asc(public_price), desc(Product.id))
        elif params.sort == "price_desc":
            stmt = stmt.order_by(no_public_price, desc(public_price), desc(Product.id))
        elif params.sort == "name":
            fallback_order = case(
                {
                    code: position
                    for position, code in enumerate(LANGUAGE_FALLBACKS[params.locale])
                },
                value=ProductTranslation.language_code,
            )
            localized_name = (
                select(ProductTranslation.name)
                .where(
                    ProductTranslation.product_id == Product.id,
                    ProductTranslation.language_code.in_(LANGUAGE_FALLBACKS[params.locale]),
                    ProductTranslation.name.is_not(None),
                    func.trim(ProductTranslation.name) != "",
                )
                .order_by(fallback_order)
                .limit(1)
                .scalar_subquery()
            )
            stmt = stmt.order_by(asc(localized_name), desc(Product.id))
        elif params.status == "trash":
            stmt = stmt.order_by(desc(Product.trashed_at), desc(Product.id))
        else:
            # Default sorting: newest products first
            stmt = stmt.order_by(desc(Product.created_at), desc(Product.id))

        # Pagination offset
        offset = (params.page - 1) * params.limit
        stmt = stmt.offset(offset).limit(params.limit)

        result = await db.execute(stmt)
        products = result.scalars().all()

        return list(products), total_items, total_pages

    @staticmethod
    async def get_admin_product(db: AsyncSession, product_id: int) -> Product | None:
        """A product the admin can edit: visible or hidden, but not in the trash."""
        return await ProductService.get_product_by_id(db, product_id, CURRENT)

    @staticmethod
    async def get_product_by_id(db: AsyncSession, product_id: int, scope: dict | None = None) -> Product | None:
        stmt = (
            select(Product)
            .options(
                selectinload(Product.category),
                selectinload(Product.rooms),
                selectinload(Product.images),
                selectinload(Product.translations),
            )
            .where(Product.id == product_id)
            .execution_options(**(scope or {}))
        )
        result = await db.execute(stmt)
        return result.scalar_one_or_none()

    @staticmethod
    async def get_categories(db: AsyncSession) -> List[Category]:
        stmt = select(Category).order_by(asc(Category.display_order), asc(Category.id))
        result = await db.execute(stmt)
        return list(result.scalars().all())

    @staticmethod
    async def get_rooms(db: AsyncSession) -> List[Room]:
        stmt = select(Room).order_by(asc(Room.display_order), asc(Room.id))
        result = await db.execute(stmt)
        return list(result.scalars().all())
