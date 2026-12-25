"""Plan and apply bulk changes from a product workbook.

A preview and an apply build the same plan from the same file. The plan's fingerprint covers
the file, every planned write and the current state of every matched product, so an apply is
refused when anything differs from what the owner was shown.
"""
import asyncio
import hashlib
import json
import re
import unicodedata
from dataclasses import dataclass, field
from datetime import datetime, timezone
from urllib.parse import urlsplit

from pydantic import ValidationError
from sqlalchemy import select, text
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.config import settings
from app.models.product import Product
from app.models.product_scope import CURRENT, EVERY
from app.schemas.product import ProductCreate, ProductUpdate, public_image_url
from app.services.excel_file import (
    BY_KEY,
    CLEAR,
    CLEAR_TEXT,
    COLUMNS,
    LANGUAGES,
    Sheet,
    clean_text,
    read_workbook,
    write_workbook,
)
from app.services.product_service import ProductService, fold_accents

# The same lists as frontend/lib/constants.ts and frontend/lib/image-hosts.mjs; a test compares them.
SUB_CATEGORIES = [
    ("straight-sofa", "Sofa băng & văng", "sofa"),
    ("sectional-corner-sofa", "Sofa góc (L & U)", "sofa"),
    ("sofa-set", "Bộ ghế sofa", "sofa"),
    ("sofa-bed", "Sofa giường", "sofa"),
    ("dining-table-set", "Bộ bàn ăn", "ban"),
    ("coffee-table", "Bàn trà", "ban"),
    ("bed", "Giường ngủ", "giuong"),
    ("dressing-table-nightstand", "Bàn trang điểm & Tủ đầu giường", "giuong"),
    ("armchair-lounge-chair", "Ghế Armchair & Thư giãn", "ghe"),
]
SUB_CATEGORY_LABELS = {slug: label for slug, label, _ in SUB_CATEGORIES}
EXTERNAL_IMAGE_HOSTS = ["images.unsplash.com", "static.wixstatic.com"]

TRANSLATED = ("name", "description", "short_description", "material", "color", "dimensions_text", "seo_title", "seo_description")
LEGACY = {"name": "name", "description": "description", "material": "material", "color": "color", "dimensions_text": "dimensions"}
FLAGS = [column.key for column in COLUMNS if column.kind == "flag"]
CLEARABLE = {
    column.key for column in COLUMNS
    if column.key not in {"id", "name_vi", "price", "slug", "rating", *FLAGS}
}
MAX_LISTED = 200
RELATIONS = [selectinload(getattr(Product, name)) for name in ("category", "rooms", "images", "translations")]


class StalePlanError(Exception):
    pass


def match_key(value) -> str:
    return " ".join(unicodedata.normalize("NFC", str(value)).casefold().split())


class Choices:
    """Category or room names and slugs, refusing a name that means two different things."""

    def __init__(self, items):
        self.items = {item.id: item for item in items}
        self._by_slug = {match_key(item.slug): item for item in items}
        self._by_name: dict[str, list] = {}
        for item in items:
            self._by_name.setdefault(match_key(item.name), []).append(item)

    def label(self, item) -> str:
        name = clean_text(item.name)
        return name if self.find(name) is item and not re.search(r"[;\n]", name) else item.slug

    def find(self, value):
        key = match_key(value)
        named = self._by_name.get(key, [])
        slug = self._by_slug.get(key)
        matches = {item.id: item for item in [*named, *([slug] if slug else [])]}
        return next(iter(matches.values())) if len(matches) == 1 else None

    def listed(self):
        return [(self.label(item), item.slug) for item in self.items.values()]


@dataclass
class Change:
    action: str  # add, update, same or delete
    row: int
    product: Product | None = None
    data: ProductCreate | ProductUpdate | None = None
    before: dict = field(default_factory=dict)
    after: dict = field(default_factory=dict)


@dataclass
class Plan:
    sheet: Sheet
    changes: list[Change] = field(default_factory=list)
    not_found: list[dict] = field(default_factory=list)
    in_trash: list[dict] = field(default_factory=list)
    fingerprint: str = ""
    total_products: int = 0

    def count(self, action):
        return sum(change.action == action for change in self.changes)


async def lock_catalogue(db: AsyncSession):
    """Stop other writes while a plan is checked and applied. Visitors can still read."""
    if db.get_bind().dialect.name == "postgresql":
        await db.execute(text("SET LOCAL lock_timeout = '10s'"))
        await db.execute(text(
            "LOCK TABLE products, product_translations, product_images, product_rooms IN SHARE ROW EXCLUSIVE MODE"
        ))


def _images(product) -> list[str]:
    """Cover first, as the single-product form lists them."""
    return [image.image_url for image in sorted(product.images, key=lambda image: not image.is_primary)]


def product_cells(product, categories: Choices, rooms: Choices) -> dict:
    """Current values of a product exactly as the export writes them."""
    room_ids = {room.id for room in product.rooms}
    cells = {
        "id": product.id,
        "sku": product.sku,
        "slug": product.slug,
        "price": int(product.price),
        "original_price": None if product.original_price is None else int(product.original_price),
        "category": categories.label(product.category) if product.category else None,
        "sub_category": SUB_CATEGORY_LABELS.get(product.sub_category, product.sub_category),
        "rooms": "; ".join(rooms.label(room) for room in rooms.items.values() if room.id in room_ids),
        "images": "\n".join(public_image_url(url) for url in _images(product)),
        "rating": product.rating,
        **{key: getattr(product, key) for key in FLAGS},
    }
    translations = {item.language_code: item for item in product.translations}
    for code in LANGUAGES:
        content = translations.get(code)
        for key in TRANSLATED:
            legacy = getattr(product, LEGACY[key]) if code == "vi" and key in LEGACY else None
            cells[f"{key}_{code}"] = getattr(content, key) if content else legacy
        specs = (content.specs if content else None) or {}
        cells[f"warranty_{code}"] = specs.get("warranty") or specs.get("Bảo hành")
    if not cells["name_vi"]:
        cells["name_vi"] = product.name
    return {
        key: (clean_text(value) or None) if value is not None and BY_KEY[key].kind == "text" else value
        for key, value in cells.items()
    }


def is_displayable_image(url: str) -> bool:
    if re.search(r"\s", url):
        return False
    if url.startswith("/media/products/"):
        return True
    media = settings.MEDIA_PUBLIC_BASE_URL.rstrip("/")
    if media and url.startswith(f"{media}/media/products/"):
        return True
    try:
        parts = urlsplit(url)
        return parts.scheme == "https" and parts.netloc.lower() in EXTERNAL_IMAGE_HOSTS
    except ValueError:
        return False


def make_slug(name: str, taken: set[str]) -> str:
    plain = unicodedata.normalize("NFKD", fold_accents(unicodedata.normalize("NFC", name)))
    base = re.sub(r"[^a-z0-9]+", "-", plain.encode("ascii", "ignore").decode()).strip("-")[:240].strip("-") or "san-pham"
    slug, suffix = base, 2
    while slug in taken:
        slug, suffix = f"{base}-{suffix}", suffix + 1
    return slug


def _reason(error) -> str:
    kind, context = error["type"], error.get("ctx", {})
    if kind == "string_too_long":
        return f"Quá dài (tối đa {context['max_length']} ký tự)."
    if kind == "too_long":
        return f"Quá nhiều mục (tối đa {context['max_length']})."
    if kind.startswith("decimal_") or kind.startswith("less_than"):
        return "Số quá lớn."
    if kind == "string_pattern_mismatch":
        return "Phải bắt đầu bằng https:// hoặc /media/products/."
    return "Không hợp lệ."


_FIELD_COLUMNS = {
    "name": "name_vi", "category_id": "category", "room_ids": "rooms", "description": "description_vi",
    "material": "material_vi", "color": "color_vi", "dimensions": "dimensions_text_vi", "specs": "warranty_vi",
}


def _schema_errors(sheet: Sheet, row: int, exc: ValidationError):
    seen = set()
    for error in exc.errors():
        path = error["loc"]
        if path and path[0] == "translations" and len(path) > 2:
            key = f"{path[2]}_{path[1]}"
        else:
            key = _FIELD_COLUMNS.get(path[0], path[0]) if path else None
        key = key if key in BY_KEY else None
        if (key, _reason(error)) not in seen:
            seen.add((key, _reason(error)))
            sheet.error(row, key, _reason(error))


class Planner:
    def __init__(self, sheet: Sheet, categories, rooms, index):
        self.sheet = sheet
        self.categories = Choices(categories)
        self.rooms = Choices(rooms)
        self.ids = {item.id: item for item in index}
        self.in_trash: dict[int, dict] = {}  # trashed products the file refers to
        self.skus = {clean_text(item.sku): item for item in index if item.sku and clean_text(item.sku)}
        self.unpadded = {sku.lstrip("0") for sku in self.skus if sku.isdigit()}
        self.folded_skus = {sku.casefold(): sku for sku in self.skus}
        self.names = {}
        for item in index:
            if not item.trashed_at:
                self.names.setdefault(match_key(item.name), item.id)
        self.slugs = {item.slug: item.id for item in index}
        self.seen_ids: dict[int, int] = {}
        self.seen_skus: dict[str, int] = {}
        self.seen_slugs: dict[str, int] = {}

    def trashed(self, item, what: str) -> str:
        """Remember the product so the owner is offered to restore it, and say where it is."""
        self.in_trash[item.id] = {"id": item.id, "name": item.name, "sku": item.sku}
        return f"{what} đang thuộc sản phẩm “{item.name}” (ID {item.id}) trong Thùng rác."

    def identify(self, row):
        """Return (matched, missing): the product a row means, or why there is none.

        Any doubt is recorded as an error and gives (None, "error").
        """
        if row.unreadable & {"id", "sku"}:
            return None, "error"
        errors = len(self.sheet.errors)
        product_id, sku = row.values.get("id"), row.values.get("sku")
        if product_id is CLEAR:
            self.sheet.error(row.number, "id", f"Không dùng {CLEAR_TEXT} cho ID; hãy để ô trống.")
            product_id = None
        sku = None if sku is CLEAR else sku
        by_id = self.ids.get(product_id)
        by_sku = self.skus.get(sku)
        if product_id is not None and product_id in self.seen_ids:
            self.sheet.error(row.number, "id", f"ID {product_id} bị trùng với dòng {self.seen_ids[product_id]}.")
        if sku and sku in self.seen_skus:
            self.sheet.error(row.number, "sku", f"SKU “{sku}” bị trùng với dòng {self.seen_skus[sku]}.")
        if product_id is not None:
            self.seen_ids.setdefault(product_id, row.number)
        if sku:
            self.seen_skus.setdefault(sku, row.number)
        if sku and not by_sku and row.sku_is_number and sku.lstrip("0") in self.unpadded:
            self.sheet.error(row.number, "sku", f"SKU {sku} có thể đã bị Excel bỏ số 0 ở đầu. Hãy định dạng ô là Text và ghi đủ SKU.")
        if product_id is not None and sku:
            current = by_id and by_id.sku and clean_text(by_id.sku)
            if by_id and by_sku and by_sku is not by_id and by_sku.trashed_at:
                message = self.trashed(by_sku, f"SKU “{sku}”")
                self.sheet.error(row.number, "sku", f"{message} Hãy khôi phục sản phẩm đó, hoặc dùng SKU khác.")
            elif (by_sku and by_sku is not by_id) or (current and current != sku):
                owner = f"SKU “{sku}” là của sản phẩm ID {by_sku.id}" if by_sku else f"sản phẩm ID {product_id} đang có SKU “{current}”"
                self.sheet.error(row.number, "sku", f"ID và SKU không khớp: {owner}.")
        if len(self.sheet.errors) > errors:
            return None, "error"
        matched = by_id if product_id is not None else by_sku
        if matched:
            other = self.seen_ids.get(matched.id)
            if other is not None and other != row.number:
                self.sheet.error(row.number, None, f"Dòng này và dòng {other} cùng chỉ một sản phẩm (ID {matched.id}).")
                return None, "error"
            self.seen_ids[matched.id] = row.number
            return matched, ""
        return None, "id" if product_id is not None else "sku" if sku else "none"

    def import_row(self, row, product) -> Change | None:
        """Check one add or update row. Returns None when it has errors."""
        errors = len(self.sheet.errors)
        before = product_cells(product, self.categories, self.rooms) if product else {}
        after = {}
        for key, value in row.values.items():
            if key == "id":
                continue
            if value is CLEAR:
                if key not in CLEARABLE:
                    self.sheet.error(row.number, key, f"Không thể xóa trống cột này bằng {CLEAR_TEXT}.")
                    continue
                value = None
            if before.get(key) in (None, "") if value is None else self._same(key, value, before.get(key)):
                continue
            after[key] = value

        payload, translations = {}, {}
        self._category(row, product, before, after, payload)
        self._rooms(row, product, after, payload)
        self._payload_images(row, product, after, payload)
        for key in ("sku", "price", "original_price", "rating", *FLAGS):
            if key in after:
                payload[key] = after[key]
        self._slug(row, product, after, payload)
        self._translations(row, product, before, after, translations)
        if translations:
            payload["translations"] = translations
        if not product:
            for key in ("name_vi", "price"):
                if key not in after and key not in row.unreadable:
                    hint = "; nhập 0 để hiển thị “Liên hệ”" if key == "price" else ""
                    self.sheet.error(row.number, key, f"Bắt buộc khi thêm sản phẩm mới{hint}.")
        if len(self.sheet.errors) > errors or row.unreadable:
            return None

        try:
            if product:
                data = ProductUpdate(**payload)
            else:
                vi = translations["vi"]
                data = ProductCreate(**payload, **{legacy: vi[key] for key, legacy in LEGACY.items() if key in vi})
        except ValidationError as exc:
            _schema_errors(self.sheet, row.number, exc)
            return None
        if product and (product.specs or {}).get("variants") and {"price", "original_price"} & set(after):
            self.sheet.warnings.append(f"Dòng {row.number}: sản phẩm có giá riêng cho từng tùy chọn; giá tùy chọn không đổi theo file này.")
        action = "add" if not product else "update" if after else "same"
        return Change(action, row.number, product, data, before, after)

    @staticmethod
    def _same(key, value, current) -> bool:
        if current is None:
            return False
        if BY_KEY[key].kind == "rating":
            return abs(value - current) < 1e-6
        return value == current

    def _category(self, row, product, before, after, payload):
        category = product.category if product else None
        if "category" in after:
            category = None
            if after["category"] is not None:
                category = self.categories.find(after["category"])
                if category is None:
                    self.sheet.error(row.number, "category", f"Không có danh mục “{after['category'][:60]}”. Xem trang Hướng dẫn của file mẫu.")
                    return
            if product and product.category_id == (category.id if category else None):
                del after["category"]
            else:
                payload["category_id"] = category.id if category else None
        if "category" in after or "sub_category" in after:
            wanted = after.get("sub_category", before.get("sub_category"))
            if wanted is not None:
                options = [item for item in SUB_CATEGORIES if category and item[2] == category.slug]
                slug = next((slug for slug, label, _ in options if match_key(wanted) in (match_key(slug), match_key(label))), None)
                if slug is None:
                    self.sheet.error(
                        row.number, "sub_category",
                        f"Danh mục con “{wanted[:60]}” không thuộc danh mục “{category.name if category else 'trống'}”. "
                        f"Chọn lại, hoặc ghi {CLEAR_TEXT} để bỏ danh mục con.",
                    )
                elif product and slug == product.sub_category:
                    after.pop("sub_category", None)
                else:
                    payload["sub_category"] = slug
            elif "sub_category" in after:
                payload["sub_category"] = None

    def _rooms(self, row, product, after, payload):
        if "rooms" in after:
            found, unknown = [], []
            for part in re.split(r"[;\n]", after["rooms"] or ""):
                if not part.strip():
                    continue
                names = [part] if self.rooms.find(part) else part.split(",")
                for name in filter(str.strip, names):
                    room = self.rooms.find(name)
                    (found if room else unknown).append(room or name.strip())
            if unknown:
                self.sheet.error(row.number, "rooms", f"Không có phòng “{'”, “'.join(name[:60] for name in unknown[:5])}”. Xem trang Hướng dẫn của file mẫu.")
            ids = sorted({room.id for room in found})
            if product and ids == sorted(room.id for room in product.rooms):
                del after["rooms"]
            else:
                payload["room_ids"] = ids

    def _payload_images(self, row, product, after, payload):
        if "images" not in after:
            return
        urls = [url.strip() for url in (after["images"] or "").split("\n") if url.strip()]
        stored = _images(product) if product else []
        known = {clean_text(shown): url for url in stored for shown in (url, public_image_url(url))}
        for position, url in enumerate(urls, start=1):
            if url not in known and not is_displayable_image(url):
                self.sheet.error(
                    row.number, "images",
                    f"Ảnh thứ {position} không dùng được: {url[:120]}. Mỗi ảnh một dòng trong ô; chỉ dùng ảnh từ máy chủ media của shop "
                    f"(/media/products/...) hoặc {', '.join(EXTERNAL_IMAGE_HOSTS)}.",
                )
                return
        urls = [known.get(url, url) for url in urls]
        if product and urls == stored:
            del after["images"]
            return
        payload["images"] = [
            {"image_url": url, "is_primary": position == 0, "display_order": position}
            for position, url in enumerate(urls)
        ]

    def _slug(self, row, product, after, payload):
        slug = after.get("slug")
        if slug is None and (product or not after.get("name_vi")):
            return
        if slug is None:
            slug = after["slug"] = make_slug(after["name_vi"], self.slugs.keys() | self.seen_slugs.keys())
        elif slug in self.slugs and self.ids[self.slugs[slug]].trashed_at:
            message = self.trashed(self.ids[self.slugs[slug]], "Slug này")
            self.sheet.error(row.number, "slug", f"{message} Hãy khôi phục sản phẩm đó, hoặc dùng slug khác.")
            return
        elif slug in self.slugs or slug in self.seen_slugs:
            owner = f"sản phẩm ID {self.slugs[slug]}" if slug in self.slugs else f"dòng {self.seen_slugs[slug]}"
            self.sheet.error(row.number, "slug", f"Slug này đã được dùng cho {owner}.")
            return
        self.seen_slugs[slug] = row.number
        payload["slug"] = slug

    def _translations(self, row, product, before, after, translations):
        stored = {item.language_code: item for item in product.translations} if product else {}
        for code in LANGUAGES:
            content = {key: after[f"{key}_{code}"] for key in TRANSLATED if f"{key}_{code}" in after}
            warranty = f"warranty_{code}"
            if warranty in after:
                if len(after[warranty] or "") > 100:
                    self.sheet.error(row.number, warranty, "Quá dài (tối đa 100 ký tự).")
                specs = dict((stored[code].specs if code in stored else None) or {})
                specs.pop("Bảo hành", None)
                specs.pop("warranty", None)
                if after[warranty]:
                    specs["warranty"] = after[warranty]
                content["specs"] = specs or None
            if content:
                translations[code] = content
        if translations and product and "vi" not in stored:
            # A product without Vietnamese content gets it from its main record first.
            translations["vi"] = {
                **{key: before[f"{key}_vi"] for key in LEGACY if before[f"{key}_vi"] is not None},
                **translations.get("vi", {}),
            }

    def note_possible_duplicates(self, row, after):
        """An add nobody can recognise later deserves a warning, not a silent copy."""
        same_name = self.names.get(match_key(after["name_vi"]))
        sku = after.get("sku")
        if sku and (other := self.folded_skus.get(sku.casefold())):
            self.sheet.warnings.append(f"Dòng {row.number}: SKU “{sku}” chỉ khác chữ hoa/thường với SKU “{other}” đang có; sẽ thêm thành sản phẩm mới.")
        if same_name:
            self.sheet.warnings.append(f"Dòng {row.number}: đã có sản phẩm cùng tên (ID {same_name}); sẽ thêm một sản phẩm nữa.")
        elif not sku:
            self.sheet.warnings.append(f"Dòng {row.number}: không có SKU, nên nhập lại file này lần sau sẽ thêm trùng.")


async def _load_products(db, ids=None) -> list[Product]:
    statement = select(Product).options(*RELATIONS).order_by(Product.id).execution_options(populate_existing=True, **CURRENT)
    if ids is not None:
        statement = statement.where(Product.id.in_(ids))
    return list((await db.execute(statement)).scalars())


async def read_upload(content: bytes, delete: bool) -> Sheet:
    # Parsing is plain CPU work; a thread keeps the shop pages answering meanwhile.
    return await asyncio.to_thread(read_workbook, content, ("id", "sku") if delete else None)


async def build_plan(db: AsyncSession, content: bytes, sheet: Sheet, delete: bool) -> Plan:
    categories, rooms = await ProductService.get_categories(db), await ProductService.get_rooms(db)
    # Trashed products are included: their ID, SKU and slug stay reserved.
    index = (await db.execute(
        select(Product.id, Product.sku, Product.slug, Product.name, Product.trashed_at)
        .order_by(Product.id).execution_options(**EVERY)
    )).all()
    planner = Planner(sheet, categories, rooms, index)
    plan = Plan(sheet, total_products=sum(not item.trashed_at for item in index))

    targets = []
    for row in sheet.rows:
        matched, missing = planner.identify(row)
        if missing == "error":
            continue
        if delete and missing == "none":
            sheet.error(row.number, None, "Dòng này không có ID và SKU nên không biết xóa sản phẩm nào.")
        elif missing == "id" or (delete and missing == "sku"):
            key = "id" if row.values.get("id") is not None else "sku"
            value = row.values[key]
            plan.not_found.append({"row": row.number, "key": BY_KEY[key].heading, "value": clean_text(value)[:120]})
            if not delete:
                sheet.error(row.number, "id", f"Không tìm thấy sản phẩm ID {value}. Nếu muốn thêm mới, hãy để trống ô ID.")
        elif matched and matched.trashed_at:
            key = "id" if row.values.get("id") is not None else "sku"
            if delete:
                plan.not_found.append({"row": row.number, "key": BY_KEY[key].heading, "value": f"{clean_text(row.values[key])[:120]}, đã ở Thùng rác"})
            else:
                message = planner.trashed(matched, f"{BY_KEY[key].heading} này")
                sheet.error(row.number, key, f"{message} Hãy khôi phục sản phẩm đó rồi nhập lại{', hoặc dùng SKU khác' if key == 'sku' else ''}.")
        else:
            targets.append((row, matched.id if matched else None))

    products = {item.id: item for item in await _load_products(db, [target for _, target in targets if target])}
    for row, target in targets:
        product = products[target] if target else None
        if delete:
            before = product_cells(product, planner.categories, planner.rooms)
            plan.changes.append(Change("delete", row.number, product, before=before))
            continue
        change = planner.import_row(row, product)
        if change:
            plan.changes.append(change)
            if change.action == "add":
                planner.note_possible_duplicates(row, change.after)

    plan.in_trash = list(planner.in_trash.values())
    sheet.errors.sort(key=lambda error: error["row"] or 0)
    digest = hashlib.sha256(hashlib.sha256(content).digest())
    digest.update(json.dumps(
        [delete, len(sheet.errors)] + [
            [
                change.action, change.row, change.product and change.product.id,
                change.data and change.data.model_dump(mode="json", exclude_unset=True), change.before,
                change.product and change.product.specs,
            ]
            for change in plan.changes
        ],
        sort_keys=True, default=str,
    ).encode())
    plan.fingerprint = digest.hexdigest()
    return plan


def _show(key, value) -> str:
    if value is None or value == "":
        return "(trống)"
    if isinstance(value, bool):
        return "Có" if value else "Không"
    if isinstance(value, float):
        return f"{value:g}"
    value = str(value)
    return value if len(value) <= 120 else f"{value[:120]}…"


async def preview(db: AsyncSession, content: bytes, delete: bool) -> dict:
    return describe(await build_plan(db, content, await read_upload(content, delete), delete))


def describe(plan: Plan) -> dict:
    """The preview shown to the owner. Long lists are cut; the counts never are."""
    listed = [change for change in plan.changes if change.action != "same"]
    blocked = bool(plan.sheet.errors)
    return {
        "counts": {
            "add": plan.count("add"), "update": plan.count("update"), "same": plan.count("same"),
            "delete": plan.count("delete"), "not_found": len(plan.not_found), "errors": len(plan.sheet.errors),
        },
        "total_products": plan.total_products,
        "example_rows": plan.sheet.example_rows,
        "errors": plan.sheet.errors[:MAX_LISTED],
        "warnings": plan.sheet.warnings[:MAX_LISTED],
        "not_found": plan.not_found[:MAX_LISTED],
        "in_trash": plan.in_trash,
        "items": [
            {
                "row": change.row, "action": change.action, "id": change.product and change.product.id,
                "sku": change.after.get("sku") or change.before.get("sku"),
                "name": change.before.get("name_vi") or change.after.get("name_vi"),
                "changes": [
                    {"field": BY_KEY[key].heading, "old": _show(key, change.before.get(key)), "new": _show(key, value)}
                    for key, value in change.after.items()
                ] if change.action == "update" else [],
            }
            for change in listed[:MAX_LISTED]
        ],
        # Without a fingerprint nothing can be applied.
        "fingerprint": None if blocked or not listed else plan.fingerprint,
    }


async def apply_plan(db: AsyncSession, content: bytes, delete: bool, fingerprint: str) -> dict:
    """Re-check the file against the current data, then write everything or nothing."""
    sheet = await read_upload(content, delete)  # before the lock, which should be short
    try:
        await lock_catalogue(db)
        plan = await build_plan(db, content, sheet, delete)
        if plan.sheet.errors or plan.fingerprint != fingerprint:
            raise StalePlanError
        if delete:
            now = datetime.now(timezone.utc)
            for change in plan.changes:
                change.product.trashed_at = now
        else:
            rooms = {room.id: room for room in await ProductService.get_rooms(db)}
            images = []
            for change in plan.changes:
                chosen = [rooms[room_id] for room_id in (change.data.room_ids or [])]
                if change.action == "add":
                    db.add(ProductService.new_product(change.data, chosen))
                elif change.action == "update":
                    ProductService.change_product(change.product, change.data, chosen)
                    if change.data.images is not None:
                        images.append((change.product, change.data.images))
            await ProductService.replace_images(db, images)
        await db.commit()
    except BaseException:
        await db.rollback()
        raise
    return {action: plan.count(action) for action in ("add", "update", "same", "delete")}


async def _reference(db):
    categories = Choices(await ProductService.get_categories(db))
    rooms = Choices(await ProductService.get_rooms(db))
    names = {item.slug: categories.label(item) for item in categories.items.values()}
    sub_categories = [(label, slug, names[parent]) for slug, label, parent in SUB_CATEGORIES if parent in names]
    return categories, rooms, sub_categories


async def template(db: AsyncSession) -> bytes:
    categories, rooms, sub_categories = await _reference(db)
    return await asyncio.to_thread(write_workbook, [], categories.listed(), sub_categories, rooms.listed(), True)


async def export(db: AsyncSession, products: list[Product] | None = None) -> bytes:
    categories, rooms, sub_categories = await _reference(db)
    if products is None:
        products = await _load_products(db)
    rows = [product_cells(product, categories, rooms) for product in products]
    return await asyncio.to_thread(write_workbook, rows, categories.listed(), sub_categories, rooms.listed())


async def export_matched(db: AsyncSession, content: bytes) -> bytes:
    """Export the products a delete file would move to the trash."""
    plan = await build_plan(db, content, await read_upload(content, True), delete=True)
    return await export(db, [change.product for change in plan.changes])
