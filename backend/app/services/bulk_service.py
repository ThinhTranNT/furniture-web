"""One action on many products: preview it, then apply exactly what was previewed.

As with Excel, a preview and an apply build the same plan. Its fingerprint covers the action, the
chosen products, their current state and every planned write, so an apply is refused when anything
differs from what the owner confirmed.
"""
import hashlib
import json
from dataclasses import dataclass, field
from datetime import datetime, timezone

from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import load_only

from app.models.category import Category
from app.models.contact_click import ContactClick
from app.models.product import Product
from app.models.product_image import ProductImage
from app.models.product_room import ProductRoom
from app.models.product_scope import CURRENT, TRASH
from app.models.product_translation import ProductTranslation
from app.schemas.product import ProductQueryParams
from app.schemas.product_bulk import MAX_SELECTED, BulkRequest
from app.services import discount
from app.services.excel_service import SUB_CATEGORIES, SUB_CATEGORY_LABELS, StalePlanError, lock_catalogue
from app.services.product_service import ProductService

MAX_LISTED = 200
MAX_EXAMPLES = 5


class BulkError(ValueError):
    """The request cannot be done; the message is shown to the shop owner."""


@dataclass
class Plan:
    selected: list[Product]
    missing: int
    changes: dict[int, dict] = field(default_factory=dict)  # product id -> new column values
    notes: list[str] = field(default_factory=list)
    cleared: list[dict] = field(default_factory=list)
    prices: dict[int, list[discount.PriceLine]] = field(default_factory=dict)
    fingerprint: str = ""


async def _select(db: AsyncSession, request: BulkRequest) -> list[Product]:
    in_trash = request.action in ("restore", "erase")
    statement = select(Product).options(load_only(
        Product.name, Product.sku, Product.price, Product.original_price, Product.price_on_request,
        Product.category_id, Product.sub_category, Product.is_hidden, Product.trashed_at,
        Product.updated_at, Product.specs,
    ))
    scope = TRASH if in_trash else CURRENT
    if request.ids is not None:
        statement = statement.where(Product.id.in_(set(request.ids)))
    else:
        status = "trash" if in_trash else request.filter.status or "current"
        conditions, scope = ProductService.matching(ProductQueryParams(
            **request.filter.model_dump(exclude={"status"}), status=status, search_all_languages=True,
        ))
        statement = statement.where(*conditions)
    statement = statement.order_by(Product.id).limit(MAX_SELECTED + 1)
    products = list((await db.execute(statement.execution_options(populate_existing=True, **scope))).scalars())
    if len(products) > MAX_SELECTED:
        raise BulkError("Mỗi lần chỉ làm được tối đa 5.000 sản phẩm. Hãy lọc bớt rồi làm từng phần.")
    return products


async def _change_category(db, plan: Plan, category_id: int | None):
    category = await db.get(Category, category_id) if category_id is not None else None
    if category_id is not None and category is None:
        raise BulkError("Danh mục không còn tồn tại. Hãy tải lại trang.")
    allowed = {slug for slug, _, parent in SUB_CATEGORIES if category and parent == category.slug}
    for product in plan.selected:
        if product.category_id == category_id:
            continue
        values = {"category_id": category_id}
        if product.sub_category and product.sub_category not in allowed:
            values["sub_category"] = None
            plan.cleared.append({
                "id": product.id, "name": product.name,
                "sub_category": SUB_CATEGORY_LABELS.get(product.sub_category, product.sub_category),
            })
        plan.changes[product.id] = values


def _change_prices(plan: Plan, percent: int | None):
    skipped = {discount.SKIP_ON_REQUEST: 0, discount.SKIP_ZERO: 0, discount.SKIP_UNREADABLE: 0}
    dearer = 0
    for product in plan.selected:
        change = discount.price_change(product, percent)
        if change.skipped:
            skipped[change.skipped] += 1
        elif change.values:
            plan.changes[product.id] = change.values
            plan.prices[product.id] = change.lines
            dearer += percent is not None and any(line.new > line.old for line in change.lines)
    for reason, text in (
        (discount.SKIP_ON_REQUEST, "bỏ qua vì đang để giá “Liên hệ”"),
        (discount.SKIP_ZERO, "bỏ qua vì giá bán hoặc giá một tùy chọn sẽ thành 0"),
        (discount.SKIP_UNREADABLE, "bỏ qua vì có giá không đọc được; hãy sửa giá trong form"),
    ):
        if skipped[reason]:
            plan.notes.append(f"{skipped[reason]} sản phẩm {text}.")
    if dearer:
        plan.notes.append(
            f"{dearer} sản phẩm đang giảm nhiều hơn {percent}% nên giá bán sẽ TĂNG lên, vì mức giảm mới thay mức cũ."
        )


async def build_plan(db: AsyncSession, request: BulkRequest) -> Plan:
    products = await _select(db, request)
    plan = Plan(products, missing=len(set(request.ids or [])) - len(products) if request.ids else 0)
    action = request.action
    if action == "category":
        await _change_category(db, plan, request.category_id)
    elif action in ("discount", "undo_discount"):
        _change_prices(plan, request.percent)
    elif action in ("hide", "show"):
        hidden = action == "hide"
        plan.changes = {item.id: {"is_hidden": hidden} for item in products if item.is_hidden != hidden}
    else:
        plan.changes = {item.id: {} for item in products}
        still_hidden = sum(item.is_hidden for item in products)
        if action == "restore" and still_hidden:
            plan.notes.append(f"{still_hidden} sản phẩm đã ẩn từ trước nên sau khi khôi phục vẫn ẩn với khách.")
    if plan.missing:
        plan.notes.append(f"{plan.missing} sản phẩm đã chọn không còn trong danh sách này nên bị bỏ qua.")

    digest = hashlib.sha256(json.dumps(
        [
            request.model_dump(mode="json", include={"action", "filter", "category_id", "percent"}),
            sorted(set(request.ids or [])),
            [
                [item.id, item.updated_at, item.name, item.is_hidden, item.trashed_at, item.category_id,
                 item.sub_category, item.price, item.original_price, item.price_on_request, item.specs]
                for item in products
            ],
            [[key, values] for key, values in plan.changes.items()],
        ],
        sort_keys=True, default=str,
    ).encode())
    plan.fingerprint = digest.hexdigest()
    return plan


async def _examples(db, plan: Plan) -> list[dict]:
    """A few old and new prices, with some products that have variants when there are any."""
    changed = [item for item in plan.selected if item.id in plan.prices]
    with_variants = [item for item in changed if any(line.variant for line in plan.prices[item.id])]
    chosen = with_variants[:2]
    chosen += [item for item in changed if item not in chosen][:MAX_EXAMPLES - len(chosen)]
    rows = await db.execute(
        select(ProductTranslation.product_id, ProductTranslation.specs)
        .where(ProductTranslation.product_id.in_([item.id for item in chosen]), ProductTranslation.language_code == "vi")
    )
    names = {product_id: (specs or {}).get("variant_names") or {} for product_id, specs in rows}
    return [
        {
            "id": item.id, "name": item.name,
            "prices": [
                {
                    "label": names.get(item.id, {}).get(line.variant, line.variant) if line.variant else "Giá chính",
                    "old": line.old, "new": line.new, "original": line.original,
                }
                for line in plan.prices[item.id][:10]
            ],
        }
        for item in chosen
    ]


async def preview(db: AsyncSession, request: BulkRequest) -> dict:
    plan = await build_plan(db, request)
    changed = [item for item in plan.selected if item.id in plan.changes]
    return {
        "selected": len(plan.selected),
        "count": len(changed),
        "notes": plan.notes,
        "products": [{"id": item.id, "name": item.name, "sku": item.sku} for item in changed[:MAX_LISTED]],
        "cleared": plan.cleared[:MAX_LISTED],
        "cleared_count": len(plan.cleared),
        "examples": await _examples(db, plan),
        # Without a fingerprint nothing can be applied.
        "fingerprint": plan.fingerprint if changed else None,
    }


async def _write(db: AsyncSession, action: str, plan: Plan):
    if action == "erase":
        ids = list(plan.changes)
        # Written out rather than left to the database, so every table is covered on SQLite too.
        for model in (ContactClick, ProductImage, ProductRoom, ProductTranslation):
            await db.execute(delete(model).where(model.product_id.in_(ids)).execution_options(synchronize_session=False))
        await db.execute(delete(Product).where(Product.id.in_(ids)).execution_options(synchronize_session=False))
        return
    now = datetime.now(timezone.utc)
    common = {"trash": {"trashed_at": now}, "restore": {"trashed_at": None}}.get(action, {})
    for product in plan.selected:
        if product.id in plan.changes:
            for key, value in {**plan.changes[product.id], **common}.items():
                setattr(product, key, value)
    await db.flush()


async def apply(db: AsyncSession, request: BulkRequest, fingerprint: str) -> dict:
    """Check the plan against the current data, then write all of it or nothing."""
    try:
        await lock_catalogue(db)
        plan = await build_plan(db, request)
        if plan.fingerprint != fingerprint or not plan.changes:
            raise StalePlanError
        await _write(db, request.action, plan)
        await db.commit()
    except BaseException:
        await db.rollback()
        raise
    return {"count": len(plan.changes)}
