import math
from typing import Tuple, List
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from sqlalchemy import func, or_, desc, asc
from sqlalchemy.orm import selectinload

from app.models.product import Product
from app.models.category import Category
from app.models.room import Room
from app.models.product_room import ProductRoom
from app.models.product_image import ProductImage
from app.schemas.product import ProductQueryParams, ProductCreate, ProductUpdate

class ProductService:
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
    async def create_product(db: AsyncSession, data: ProductCreate):
        if await db.scalar(select(Product.id).where(Product.slug == data.slug)): raise ValueError("Slug already exists")
        rooms = await ProductService._relations(db, data.category_id, data.room_ids)
        values = data.model_dump(exclude={"room_ids", "images"})
        product = Product(**values, rooms=rooms, images=ProductService._images(data.images))
        db.add(product)
        try: await db.commit()
        except Exception: await db.rollback(); raise
        return await ProductService.get_product_by_id(db, product.id)

    @staticmethod
    async def update_product(db: AsyncSession, product_id: int, data: ProductUpdate):
        product = await ProductService.get_product_by_id(db, product_id)
        if not product: return None
        values = data.model_dump(exclude_unset=True, exclude={"room_ids", "images"})
        if "slug" in values and values["slug"] != product.slug and await db.scalar(select(Product.id).where(Product.slug == values["slug"], Product.id != product_id)):
            raise ValueError("Slug already exists")
        if "category_id" in values or data.room_ids is not None:
            rooms = await ProductService._relations(db, values.get("category_id", product.category_id), data.room_ids)
            if data.room_ids is not None: product.rooms = rooms
        for key, value in values.items(): setattr(product, key, value)
        if data.images is not None:
            product.images = ProductService._images(data.images)
        try: await db.commit()
        except Exception: await db.rollback(); raise
        return await ProductService.get_product_by_id(db, product_id)

    @staticmethod
    async def delete_product(db: AsyncSession, product_id: int):
        product = await ProductService.get_product_by_id(db, product_id)
        if not product: return False
        await db.delete(product)
        try: await db.commit()
        except Exception: await db.rollback(); raise
        return True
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
                selectinload(Product.images)
            )
        )
        count_stmt = select(func.count(func.distinct(Product.id)))

        # Filtering by category (by slug or name)
        if params.category:
            stmt = stmt.join(Product.category).where(
                or_(
                    func.lower(Category.slug) == params.category.lower(),
                    func.lower(Category.name) == params.category.lower()
                )
            )
            count_stmt = count_stmt.join(Product.category).where(
                or_(
                    func.lower(Category.slug) == params.category.lower(),
                    func.lower(Category.name) == params.category.lower()
                )
            )

        # Filtering by room (by room slug or name via junction table)
        if params.room:
            stmt = stmt.join(Product.rooms).where(
                or_(
                    func.lower(Room.slug) == params.room.lower(),
                    func.lower(Room.name) == params.room.lower()
                )
            )
            count_stmt = count_stmt.join(Product.rooms).where(
                or_(
                    func.lower(Room.slug) == params.room.lower(),
                    func.lower(Room.name) == params.room.lower()
                )
            )

        # Filtering by sub_category
        if params.sub_category:
            stmt = stmt.where(func.lower(Product.sub_category) == params.sub_category.lower())
            count_stmt = count_stmt.where(func.lower(Product.sub_category) == params.sub_category.lower())

        # Filtering by search (name or description)
        if params.search:
            search_pattern = f"%{params.search.strip()}%"
            search_filter = or_(
                Product.name.ilike(search_pattern),
                Product.description.ilike(search_pattern)
            )
            stmt = stmt.where(search_filter)
            count_stmt = count_stmt.where(search_filter)

        # Filtering by flags
        if params.featured is not None:
            stmt = stmt.where(Product.is_featured == params.featured)
            count_stmt = count_stmt.where(Product.is_featured == params.featured)

        if params.new_arrival is not None:
            stmt = stmt.where(Product.is_new == params.new_arrival)
            count_stmt = count_stmt.where(Product.is_new == params.new_arrival)

        if params.best_seller is not None:
            stmt = stmt.where(Product.is_best_seller == params.best_seller)
            count_stmt = count_stmt.where(Product.is_best_seller == params.best_seller)

        if params.in_stock is not None:
            stmt = stmt.where(Product.in_stock == params.in_stock)
            count_stmt = count_stmt.where(Product.in_stock == params.in_stock)

        # Execute total count
        total_result = await db.execute(count_stmt)
        total_items = total_result.scalar_one_or_none() or 0

        # Calculate pagination total_pages
        total_pages = math.ceil(total_items / params.limit) if total_items > 0 else 1

        # Sorting logic
        if params.sort == "price_asc":
            stmt = stmt.order_by(asc(Product.price))
        elif params.sort == "price_desc":
            stmt = stmt.order_by(desc(Product.price))
        elif params.sort == "name":
            stmt = stmt.order_by(asc(Product.name))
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
    async def get_product_by_id(db: AsyncSession, product_id: int) -> Product | None:
        stmt = (
            select(Product)
            .options(
                selectinload(Product.category),
                selectinload(Product.rooms),
                selectinload(Product.images)
            )
            .where(Product.id == product_id)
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
