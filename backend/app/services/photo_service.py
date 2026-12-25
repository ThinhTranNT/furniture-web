import uuid

from sqlalchemy import func, select, text
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.product import Product
from app.models.product_image import ProductImage
from app.models.product_scope import CURRENT, EVERY, TRASH
from app.schemas.product import ProductImageInput
from app.schemas.product_photo import MAX_PRODUCT_PHOTOS, PhotoAttach
from app.services import photo_storage
from app.services.photo_file import clean_photo
from app.services.photo_match import match_names
from app.services.product_service import ProductService


class PhotoConflict(Exception):
    """The product is no longer what the owner saw in the preview."""


def store_photo(content: bytes) -> str:
    """Check, clean and store one photo; return the address to save on a product."""
    storage = photo_storage.get_storage()
    cleaned, extension, content_type = clean_photo(content)
    name = f"{uuid.uuid4().hex}.{extension}"
    storage.save(name, cleaned, content_type)
    return f"/media/products/{name}"


def storage_problem() -> str:
    try:
        photo_storage.get_storage()
    except photo_storage.StorageUnavailable as exc:
        return str(exc)
    return ""


async def match_files(db: AsyncSession, names: list[str]) -> list[dict]:
    image_count = (
        select(func.count(ProductImage.id)).where(ProductImage.product_id == Product.id).scalar_subquery()
    )
    # Trashed SKUs take part, because they are still reserved: when SF-1 is in the trash,
    # SF-1.jpg must not quietly become photo 1 of SF.
    rows = await db.execute(
        select(Product.id, Product.sku, Product.name, image_count, Product.trashed_at)
        .where(Product.sku.is_not(None)).execution_options(**EVERY)
    )
    products = {sku: rest for sku, *rest in ((row[1], row[0], *row[2:]) for row in rows) if sku.strip()}
    result = []
    for match in match_names(names, list(products)):
        product_id, name, count, trashed_at = products[match.sku] if match.sku else (None, "", 0, None)
        if trashed_at:
            product_id, count = None, 0
            match = match._replace(
                status="in_trash",
                message=f"SKU {match.sku} đang ở Thùng rác (sản phẩm “{name}”). Hãy khôi phục sản phẩm rồi chọn lại ảnh.",
            )
        result.append({**match._asdict(), "product_id": product_id, "product_name": name, "image_count": count})
    return result


async def attach_photos(db: AsyncSession, data: PhotoAttach) -> int | None:
    """Add or replace a product's photos. Sending the same photos again changes nothing."""
    # Lock first, so two saves cannot both start from the same old list.
    if db.get_bind().dialect.name == "postgresql":
        # Wait for a bulk action here, before holding any row it needs; otherwise the two can deadlock.
        await db.execute(text("LOCK TABLE products IN ROW EXCLUSIVE MODE"))
    wanted = select(Product.id).where(Product.id == data.product_id)
    if not await db.scalar(wanted.with_for_update().execution_options(**CURRENT)):
        if await db.scalar(wanted.execution_options(**TRASH)):
            raise PhotoConflict(f"Sản phẩm có SKU {data.sku} đã vào Thùng rác sau khi xem trước. Hãy khôi phục sản phẩm rồi thử lại.")
        return None
    product = await ProductService.get_admin_product(db, data.product_id)
    if product.sku != data.sku:
        raise PhotoConflict("SKU của sản phẩm đã đổi sau khi xem trước. Hãy chọn lại ảnh để kiểm tra lại.")
    urls = list(data.urls)
    if data.mode == "add":
        current = sorted(product.images, key=lambda image: not image.is_primary)
        # A retry sends the whole set again: leave out what an earlier try saved, to restore the order.
        urls = [image.image_url for image in current if image.image_url not in data.urls] + urls
    if len(urls) > MAX_PRODUCT_PHOTOS:
        raise PhotoConflict(f"Sản phẩm sẽ có {len(urls)} ảnh, tối đa {MAX_PRODUCT_PHOTOS}.")
    images = [
        # Stored addresses are kept as they are, even old ones today's form would refuse.
        ProductImageInput.model_construct(image_url=url, is_primary=position == 0, display_order=position)
        for position, url in enumerate(urls)
    ]
    try:
        await ProductService.replace_images(db, [(product, images)])
        await db.commit()
    except Exception:
        await db.rollback()
        raise
    return len(urls)
