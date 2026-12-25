import uuid

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.product import Product
from app.models.product_image import ProductImage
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
    rows = await db.execute(
        select(Product.id, Product.sku, Product.name, image_count).where(Product.sku.is_not(None))
    )
    products = {sku: (product_id, name, count) for product_id, sku, name, count in rows if sku.strip()}
    result = []
    for match in match_names(names, list(products)):
        product_id, name, count = products[match.sku] if match.sku else (None, "", 0)
        result.append({**match._asdict(), "product_id": product_id, "product_name": name, "image_count": count})
    return result


async def attach_photos(db: AsyncSession, data: PhotoAttach) -> int | None:
    """Add or replace a product's photos. Sending the same photos again changes nothing."""
    # Lock first, so two saves cannot both start from the same old list.
    if not await db.scalar(select(Product.id).where(Product.id == data.product_id).with_for_update()):
        return None
    product = await ProductService.get_product_by_id(db, data.product_id)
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
