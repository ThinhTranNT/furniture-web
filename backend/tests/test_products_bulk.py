from decimal import Decimal

import pytest
import pytest_asyncio
from sqlalchemy import select

from app.core.config import settings
from app.models import ContactClick, Product, ProductImage, ProductRoom, ProductTranslation
from app.models.product_scope import EVERY
from app.schemas.product_bulk import MAX_SELECTED
from app.services import bulk_service
from app.services.contact_click_service import cambodia_day
from tests.test_products import seed_test_data  # noqa: F401  (autouse fixture)
from tests.test_products_excel import dump

pytestmark = pytest.mark.asyncio
BASE = "/api/products/admin/bulk"
KEY = {"X-Admin-Key": "test-key"}


@pytest.fixture(autouse=True)
def admin_key(monkeypatch):
    monkeypatch.setattr(settings, "ADMIN_API_KEY", "test-key")


@pytest_asyncio.fixture
async def ids(db_session):
    """Sofa, table and lamp."""
    return list((await db_session.execute(select(Product.id).order_by(Product.id))).scalars())


async def preview(client, action, **request):
    response = await client.post(f"{BASE}/preview", json={"action": action, **request}, headers=KEY)
    assert response.status_code == 200, response.text
    return response.json()


async def apply(client, action, fingerprint, **request):
    return await client.post(f"{BASE}/apply", json={"action": action, "fingerprint": fingerprint, **request}, headers=KEY)


async def run(client, action, **request):
    shown = await preview(client, action, **request)
    response = await apply(client, action, shown["fingerprint"], **request)
    assert response.status_code == 200, response.text
    assert response.json()["count"] == shown["count"]
    return shown


async def stored(db, product_id) -> Product:
    statement = select(Product).where(Product.id == product_id).execution_options(populate_existing=True, **EVERY)
    return (await db.execute(statement)).scalar_one()


async def set_prices(db, product_id, price, original=None, variants=None, on_request=False):
    product = await stored(db, product_id)
    product.price, product.original_price, product.price_on_request = Decimal(price), original, on_request
    product.specs = {"dimensions": "1x1", **({"variants": variants} if variants is not None else {})}
    await db.commit()


async def prices(db, product_id):
    product = await stored(db, product_id)
    original = None if product.original_price is None else int(product.original_price)
    return int(product.price), original, [
        (item.get("price"), item.get("original_price")) for item in (product.specs or {}).get("variants", []) if isinstance(item, dict)
    ]


async def test_needs_the_admin_key(client, ids):
    for headers in ({}, {"X-Admin-Key": "wrong"}):
        for path in ("preview", "apply"):
            response = await client.post(f"{BASE}/{path}", json={"action": "trash", "ids": ids, "fingerprint": "0" * 64}, headers=headers)
            assert response.status_code == 401


@pytest.mark.parametrize("data", [
    {"action": "hide"}, {"action": "hide", "ids": []}, {"action": "hide", "ids": [1], "filter": {}},
    {"action": "delete", "ids": [1]}, {"action": "hide", "ids": [0]}, {"action": "hide", "ids": [1], "percent": 5},
    {"action": "discount", "ids": [1]}, {"action": "discount", "ids": [1], "percent": 0},
    {"action": "discount", "ids": [1], "percent": 100}, {"action": "discount", "ids": [1], "percent": 12.5},
    {"action": "discount", "ids": [1], "percent": "10"}, {"action": "category", "ids": [1]},
    {"action": "hide", "filter": {"status": "trash"}}, {"action": "hide", "filter": {"serach": "x"}},
    {"action": "hide", "filter": {"search": "\x00"}}, {"action": "hide", "ids": list(range(1, MAX_SELECTED + 2))},
])
async def test_unclear_requests_are_refused(client, db_session, ids, data):
    before = await dump(db_session)
    assert (await client.post(f"{BASE}/preview", json=data, headers=KEY)).status_code == 422
    assert (await client.post(f"{BASE}/apply", json={**data, "fingerprint": "0" * 64}, headers=KEY)).status_code == 422
    assert await dump(db_session) == before


async def test_hide_and_show(client, db_session, ids):
    assert (await run(client, "hide", ids=ids[:2]))["count"] == 2
    assert [item["id"] for item in (await client.get("/api/products")).json()["items"]] == [ids[2]]
    # Only the products that really change are counted.
    shown = await preview(client, "hide", ids=ids)
    assert (shown["selected"], shown["count"]) == (3, 1)
    shown = await preview(client, "hide", ids=ids[:2])
    assert shown["count"] == 0 and shown["fingerprint"] is None
    assert (await run(client, "show", ids=ids))["count"] == 2
    assert (await client.get("/api/products")).json()["total_items"] == 3


async def test_select_everything_that_matches_the_filter(client, db_session, ids):
    async def chosen(**filters):
        return [item["id"] for item in (await preview(client, "trash", filter=filters))["products"]]

    assert await chosen() == ids
    assert await chosen(category="sofa") == [ids[0]]
    assert await chosen(room="living-room") == [ids[0], ids[2]]
    assert await chosen(search="leather") == [ids[0]]  # every language, as in the admin list
    assert await chosen(room="living-room", search="den") == [ids[2]]
    await run(client, "hide", ids=[ids[0]])
    assert await chosen(status="hidden") == [ids[0]] and await chosen(status="visible") == ids[1:]
    await run(client, "trash", filter={"status": "visible"})
    assert await chosen() == [ids[0]]


async def test_trash_restore_and_erase(client, db_session, ids):
    db_session.add(ContactClick(product_id=ids[0], day=cambodia_day(), channel="zalo", language_code="vi", clicks=4))
    db_session.add(ContactClick(product_id=ids[2], day=cambodia_day(), channel="zalo", language_code="vi", clicks=1))
    await db_session.commit()
    await run(client, "trash", ids=ids[:2])
    assert (await stored(db_session, ids[0])).trashed_at == (await stored(db_session, ids[1])).trashed_at is not None
    # Restoring and erasing only ever touch the trash, the other actions never do.
    shown = await preview(client, "erase", ids=ids)
    assert shown["count"] == 2 and "1 sản phẩm đã chọn không còn" in shown["notes"][0]
    assert (await preview(client, "discount", ids=ids, percent=10))["selected"] == 1
    assert (await preview(client, "erase", filter={}))["count"] == 2
    assert (await preview(client, "erase", filter={"search": "milano"}))["count"] == 1

    await run(client, "restore", ids=[ids[1]])
    assert {item["id"] for item in (await client.get("/api/products")).json()["items"]} == {ids[1], ids[2]}
    await run(client, "erase", filter={})
    left = await dump(db_session)
    assert [row["id"] for row in left["products"]] == ids[1:]
    for model in (ProductTranslation, ProductImage, ProductRoom, ContactClick):
        assert ids[0] not in (await db_session.execute(select(model.product_id))).scalars().all(), model
    assert (await db_session.execute(select(ContactClick.clicks))).scalars().all() == [1]
    assert (await preview(client, "erase", filter={}))["fingerprint"] is None


async def test_restore_says_what_stays_hidden(client, ids):
    await run(client, "hide", ids=[ids[0]])
    await run(client, "trash", ids=ids)
    shown = await run(client, "restore", ids=ids)
    assert "1 sản phẩm đã ẩn từ trước" in shown["notes"][0]
    assert (await client.get("/api/products")).json()["total_items"] == 2


async def test_change_category(client, db_session, ids):
    categories = {item["slug"]: item["id"] for item in (await client.get("/api/categories")).json()}
    for product_id, sub in zip(ids, ("sofa-bed", "coffee-table", "lighting")):
        (await stored(db_session, product_id)).sub_category = sub
    await db_session.commit()
    shown = await run(client, "category", ids=ids, category_id=categories["ban"])
    assert (shown["selected"], shown["count"], shown["cleared_count"]) == (3, 2, 2)
    assert [(item["id"], item["sub_category"]) for item in shown["cleared"]] == [(ids[0], "Sofa giường"), (ids[2], "lighting")]
    state = [(item.category_id, item.sub_category) for item in [await stored(db_session, product_id) for product_id in ids]]
    assert state == [(categories["ban"], None), (categories["ban"], "coffee-table"), (categories["ban"], None)]

    # A sub-category that also belongs to the new category is kept.
    product = await stored(db_session, ids[0])
    product.sub_category = "sofa-set"
    await db_session.commit()
    assert (await run(client, "category", ids=[ids[0]], category_id=categories["sofa"]))["cleared"] == []
    assert (await stored(db_session, ids[0])).sub_category == "sofa-set"
    await run(client, "category", ids=[ids[1]], category_id=None)
    product = await stored(db_session, ids[1])
    assert (product.category_id, product.sub_category) == (None, None)
    response = await client.post(f"{BASE}/preview", json={"action": "category", "ids": ids, "category_id": 999999}, headers=KEY)
    assert response.status_code == 400 and "Danh mục không còn" in response.json()["detail"]


async def test_discount_repeat_change_and_undo(client, db_session, ids):
    await set_prices(db_session, ids[0], 1999, variants=[
        {"code": "v1", "price": 1005, "note": "giữ"}, {"code": "v2", "price": "800", "original_price": 1000},
        {"code": "v3"}, {"code": "v4", "price": 0}, {"code": "v5", "price": None},
    ])
    await set_prices(db_session, ids[1], 700, 1000)
    shown = await run(client, "discount", ids=ids[:2], percent=10)
    assert shown["count"] == 2
    assert shown["examples"][0]["prices"] == [
        {"label": "Giá chính", "old": 1999, "new": 1799, "original": 1999},
        {"label": "Cỡ lớn", "old": 1005, "new": 905, "original": 1005},  # 904.5 rounds up
        {"label": "v2", "old": 800, "new": 900, "original": 1000},
    ]
    assert "2 sản phẩm đang giảm nhiều hơn 10%" in shown["notes"][0]
    after = [await prices(db_session, product_id) for product_id in ids[:2]]
    assert after == [
        (1799, 1999, [(905, 1005), (900, 1000), (None, None), (0, None), (None, None)]),
        (900, 1000, []),
    ]
    specs = (await stored(db_session, ids[0])).specs
    assert specs["dimensions"] == "1x1" and specs["variants"][0]["note"] == "giữ" and specs["variants"][2] == {"code": "v3"}

    # The same discount again changes nothing; another one starts from the original price.
    assert (await preview(client, "discount", ids=ids[:2], percent=10))["fingerprint"] is None
    await run(client, "discount", ids=ids[:2], percent=50)
    assert await prices(db_session, ids[0]) == (1000, 1999, [(503, 1005), (500, 1000), (None, None), (0, None), (None, None)])
    await run(client, "discount", ids=ids[:2], percent=10)
    assert [await prices(db_session, product_id) for product_id in ids[:2]] == after

    assert (await run(client, "undo_discount", ids=ids[:2]))["count"] == 2
    assert await prices(db_session, ids[0]) == (1999, None, [(1005, None), (1000, None), (None, None), (0, None), (None, None)])
    assert await prices(db_session, ids[1]) == (1000, None, [])
    assert (await preview(client, "undo_discount", ids=ids[:2]))["fingerprint"] is None


@pytest.mark.parametrize("price, percent, expected", [
    (100, 1, 99), (5, 10, 5), (15, 10, 14), (25, 50, 13), (3, 50, 2), (1, 50, 1), (2, 75, 1), (999999999999999, 33, 669999999999999),
])
async def test_rounding(client, db_session, ids, price, percent, expected):
    await set_prices(db_session, ids[0], price)
    shown = await preview(client, "discount", ids=[ids[0]], percent=percent)
    exact = (price * (100 - percent) * 2 + 100) // 200  # half a dollar rounds up
    assert exact == expected
    if expected == price:  # too low a price for this discount to show
        assert shown["fingerprint"] is None
    else:
        await run(client, "discount", ids=[ids[0]], percent=percent)
        assert await prices(db_session, ids[0]) == (expected, price, [])


async def test_discount_skips_and_says_how_many(client, db_session, ids):
    await set_prices(db_session, ids[0], 500, on_request=True)
    await set_prices(db_session, ids[1], 500, variants=[{"code": "a", "price": 500}, {"code": "b", "price": 1}])
    shown = await preview(client, "discount", ids=ids[:2], percent=80)
    assert shown["count"] == 0 and shown["fingerprint"] is None
    assert shown["notes"] == [
        "1 sản phẩm bỏ qua vì đang để giá “Liên hệ”.", "1 sản phẩm bỏ qua vì giá bán hoặc giá một tùy chọn sẽ thành 0.",
    ]
    await set_prices(db_session, ids[0], 0)
    await set_prices(db_session, ids[1], 1)
    shown = await run(client, "discount", ids=ids, percent=80)
    assert shown["count"] == 1 and len(shown["notes"]) == 2
    assert [await prices(db_session, product_id) for product_id in ids] == [(0, None, []), (1, None, []), (400000, 2000000, [])]


async def test_unreadable_variant_price_is_left_alone(client, db_session, ids):
    await set_prices(db_session, ids[0], 500, variants=[{"code": "a", "price": "liên hệ"}, "hỏng"])
    shown = await preview(client, "discount", ids=[ids[0]], percent=10)
    assert shown["count"] == 0 and "không đọc được" in shown["notes"][0]


async def test_stale_selection_is_refused(client, db_session, ids):
    everything = {"filter": {"status": "visible"}}

    async def refused(change, action="trash", **request):
        shown = await preview(client, action, **request)
        await change()
        before = await dump(db_session)
        response = await apply(client, action, shown["fingerprint"], **request)
        assert response.status_code == 409 and "chưa ghi gì" in response.json()["detail"]
        assert await dump(db_session) == before

    async def edit():
        await client.patch(f"/api/products/{ids[0]}", json={"price": 5}, headers=KEY)

    async def add():
        assert (await client.post("/api/products", json={"name": "N", "slug": "n", "price": 1}, headers=KEY)).status_code == 201

    async def remove():
        await client.delete(f"/api/products/{ids[1]}", headers=KEY)

    await refused(edit, ids=ids)
    await refused(add, **everything)
    await refused(remove, "hide", ids=ids)
    # A confirmation is only good for its own request.
    shown = await preview(client, "discount", ids=[ids[2]], percent=10)
    assert (await apply(client, "discount", shown["fingerprint"], ids=[ids[2]], percent=20)).status_code == 409
    assert (await apply(client, "discount", shown["fingerprint"], ids=[ids[0]], percent=10)).status_code == 409
    assert (await apply(client, "hide", shown["fingerprint"], ids=[ids[2]])).status_code == 409
    # And only once.
    assert (await apply(client, "discount", shown["fingerprint"], ids=[ids[2]], percent=10)).status_code == 200
    assert (await apply(client, "discount", shown["fingerprint"], ids=[ids[2]], percent=10)).status_code == 409


@pytest.mark.parametrize("action, extra", [
    ("hide", {}), ("show", {}), ("trash", {}), ("category", {"category_id": None}), ("discount", {"percent": 10}),
    ("undo_discount", {}), ("restore", {}), ("erase", {}),
])
async def test_failure_while_writing_rolls_everything_back(client, db_session, ids, monkeypatch, action, extra):
    if action == "show":
        await run(client, "hide", ids=ids)
    if action == "undo_discount":
        await run(client, "discount", ids=ids, percent=10)
    if action in ("restore", "erase"):
        await run(client, "trash", ids=ids)
    before = await dump(db_session)
    shown = await preview(client, action, ids=ids, **extra)
    assert shown["count"] == 3
    write = bulk_service._write

    async def fail(db, *args):
        await write(db, *args)
        raise RuntimeError("disk full")

    monkeypatch.setattr(bulk_service, "_write", fail)
    with pytest.raises(RuntimeError):
        await apply(client, action, shown["fingerprint"], ids=ids, **extra)
    assert await dump(db_session) == before


async def test_too_many_matches_are_refused(client, ids, monkeypatch):
    monkeypatch.setattr(bulk_service, "MAX_SELECTED", 2)
    response = await client.post(f"{BASE}/preview", json={"action": "trash", "filter": {}}, headers=KEY)
    assert response.status_code == 400 and "tối đa" in response.json()["detail"]
