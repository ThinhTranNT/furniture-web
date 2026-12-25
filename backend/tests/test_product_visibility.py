"""Hidden and trashed products must be invisible on every route a visitor can reach."""
import json
import re
from pathlib import Path

import pytest
import pytest_asyncio
from sqlalchemy import func, select
from sqlalchemy.orm import aliased, selectinload

from app.core.config import settings
from app.main import app as fastapi_app
from app.models import Category, ContactClick, Product, Room
from app.models.product_scope import CURRENT, EVERY, TRASH
from app.services import contact_click_service
from tests.test_products import seed_test_data  # noqa: F401  (autouse fixture)

pytestmark = pytest.mark.asyncio
KEY = {"X-Admin-Key": "test-key"}
CLICK = {"Origin": "http://localhost:3000", "Content-Type": "text/plain"}


@pytest_asyncio.fixture(autouse=True)
async def ready(db_session, monkeypatch):
    monkeypatch.setattr(settings, "ADMIN_API_KEY", "test-key")
    monkeypatch.setattr(settings, "BACKEND_CORS_ORIGINS", "http://localhost:3000")
    contact_click_service.click_limiter.reset()
    await db_session.execute(ContactClick.__table__.delete())
    await db_session.commit()


@pytest_asyncio.fixture
async def sofa(db_session):
    """The seeded sofa: featured, new, best seller, in stock, with a category, room and SKU."""
    product = (await db_session.execute(select(Product).where(Product.slug == "sofa-da-premium-milano"))).scalar_one()
    product.sku, product.sub_category = "SOFA-1", "sofa-bed"
    await db_session.commit()
    return product.id


async def hide(client, product_id):
    assert (await client.patch(f"/api/products/{product_id}", json={"is_hidden": True}, headers=KEY)).status_code == 200


async def trash(client, product_id):
    assert (await client.delete(f"/api/products/{product_id}", headers=KEY)).status_code == 204


async def click(client, product_id):
    body = json.dumps({"product_id": product_id, "channel": "zalo", "language": "vi"})
    return (await client.post("/api/contact-clicks", content=body, headers=CLICK)).status_code


async def bulk(client, action, **request):
    data = {"action": action, **request}
    shown = (await client.post("/api/products/admin/bulk/preview", json=data, headers=KEY)).json()
    return await client.post("/api/products/admin/bulk/apply", json={**data, "fingerprint": shown["fingerprint"]}, headers=KEY)


# The list also serves the home page, search, related products and the sitemap; the detail
# route also serves favourites.
LISTS = [
    "", "?limit=100", "?category=sofa", "?category=Sofa&limit=5", "?room=living-room", "?sub_category=sofa-bed",
    "?search=milano", "?search=SOFA-1", "?search=leather&lang=en", "?featured=true", "?new_arrival=true",
    "?best_seller=true", "?in_stock=true", "?sort=price_asc", "?sort=price_desc", "?sort=name", "?sort=newest",
    "?lang=km",
]


@pytest.mark.parametrize("remove", [hide, trash])
async def test_visitors_never_see_it(client, sofa, remove):
    async def seen():
        return [sofa in [item["id"] for item in (await client.get(f"/api/products{query}")).json()["items"]] for query in LISTS]

    assert all(await seen())
    assert await click(client, sofa) == 204
    await remove(client, sofa)
    assert not any(await seen())
    # Counts and page numbers must not give it away either.
    assert (await client.get("/api/products?limit=1")).json()["total_pages"] == 2
    assert (await client.get("/api/products?search=milano")).json()["total_items"] == 0
    for language in ("vi", "en", "km"):
        assert (await client.get(f"/api/products/{sofa}?lang={language}")).status_code == 404
    assert await click(client, sofa) == 404


async def test_every_public_route_is_known():
    """A new route without the admin key must be added here, and tested above if it shows products."""
    public = set()

    def collect(routes):
        for route in routes:
            nested = getattr(route, "original_router", None)
            if nested is not None:
                collect(nested.routes)
            elif hasattr(route, "dependant"):
                def names(dependant):
                    return {getattr(dependant.call, "__name__", "")}.union(*map(names, dependant.dependencies))
                if "require_admin_key" not in names(route.dependant):
                    public.update((method, route.path) for method in route.methods)

    collect(fastapi_app.routes)
    assert public == {
        ("GET", "/health"), ("GET", "/ready"), ("GET", "/api/products"), ("GET", "/api/products/{product_id}"),
        ("GET", "/api/categories"), ("GET", "/api/rooms"), ("POST", "/api/contact-clicks"),
    }


@pytest.mark.parametrize("field, value", [("is_hidden", True), ("trashed_at", func.now())])
async def test_a_query_that_forgets_the_rule_still_hides_it(db_session, sofa, field, value):
    product = await db_session.get(Product, sofa)
    setattr(product, field, value)
    await db_session.commit()
    db_session.expunge_all()

    other = aliased(Product)
    for statement in (
        select(Product.id), select(other.id), select(Product.id).join(Product.category),
        select(Product.id).select_from(Room).join(Room.products), select(Product.id).where(Product.id == sofa).union_all(select(Product.id)),
    ):
        assert sofa not in (await db_session.execute(statement)).scalars().all(), str(statement)
    assert await db_session.scalar(select(func.count(Product.id))) == 2
    assert await db_session.scalar(select(func.count()).select_from(Product)) == 2
    assert await db_session.get(Product, sofa) is None
    category = (await db_session.execute(select(Category).where(Category.slug == "sofa").options(selectinload(Category.products)))).scalar_one()
    assert category.products == []

    async def ids(scope):
        return set((await db_session.execute(select(Product.id).execution_options(**scope))).scalars())

    assert (sofa in await ids(CURRENT), sofa in await ids(TRASH)) == ((True, False) if field == "is_hidden" else (False, True))
    assert sofa in await ids(EVERY)
    with pytest.raises(ValueError):
        await ids({"product_scope": "typo"})


async def test_app_code_never_reads_products_around_the_rule():
    for path in (Path(__file__).resolve().parents[1] / "app").rglob("*.py"):
        text = path.read_text(encoding="utf-8")
        if path.name != "product_scope.py":
            assert "Product.__table__" not in text and not re.search(r"\bFROM products\b", text, re.I), path


async def test_admin_lists(client, db_session, sofa):
    async def listed(status=""):
        items = (await client.get(f"/api/products/admin?limit=100{status}", headers=KEY)).json()
        return {item["id"] for item in items["items"]}, items["total_items"]

    others = (await listed())[0] - {sofa}
    await hide(client, sofa)
    assert await listed() == ({sofa, *others}, 3)
    assert await listed("&status=hidden") == ({sofa}, 1)
    assert await listed("&status=visible") == (others, 2)
    assert await listed("&status=trash") == (set(), 0)
    await trash(client, sofa)
    assert await listed() == (others, 2)
    assert await listed("&status=hidden") == (set(), 0)
    item = (await client.get("/api/products/admin?status=trash&search=milano", headers=KEY)).json()["items"][0]
    assert item["id"] == sofa and item["trashed_at"] and item["is_hidden"] is True
    assert (await client.get("/api/products/admin?status=trash")).status_code == 401
    assert (await client.get("/api/products/admin?status=nope", headers=KEY)).status_code == 422
    # The public answer says nothing about these fields.
    assert not {"is_hidden", "trashed_at"} & set((await client.get("/api/products")).json()["items"][0])


async def test_trashed_product_cannot_be_edited_or_trashed_again(client, sofa):
    await trash(client, sofa)
    assert (await client.patch(f"/api/products/{sofa}", json={"price": 1}, headers=KEY)).status_code == 404
    assert (await client.delete(f"/api/products/{sofa}", headers=KEY)).status_code == 404


async def test_clicks_survive_the_trash_and_go_when_erased(client, db_session, sofa):
    async def ranking():
        return [(row["product_id"], row["total"], row["is_hidden"]) for row in (await client.get("/api/contact-clicks/admin", headers=KEY)).json()["items"]]

    assert await click(client, sofa) == 204
    await hide(client, sofa)
    assert await ranking() == [(sofa, 1, True)]
    await trash(client, sofa)
    assert await ranking() == []
    assert await db_session.scalar(select(func.sum(ContactClick.clicks))) == 1

    assert (await bulk(client, "restore", ids=[sofa])).json() == {"count": 1}
    assert await ranking() == [(sofa, 1, True)]  # still hidden, as before
    await trash(client, sofa)
    assert (await bulk(client, "erase", ids=[sofa])).json() == {"count": 1}
    assert await db_session.scalar(select(func.count()).select_from(ContactClick)) == 0


async def test_restore_brings_everything_back(client, db_session, sofa):
    db_session.expunge_all()
    before = (await client.get(f"/api/products/{sofa}")).json()
    await trash(client, sofa)
    await bulk(client, "restore", ids=[sofa])
    db_session.expunge_all()
    after = (await client.get(f"/api/products/{sofa}")).json()
    assert {**after, "updated_at": before["updated_at"]} == before


async def test_sku_and_slug_stay_reserved_in_the_trash(client, db_session, sofa):
    await trash(client, sofa)
    other = (await client.get("/api/products")).json()["items"][0]["id"]
    new = {"name": "Mới", "slug": "moi", "price": 1}
    for method, url, data, label in (
        ("POST", "/api/products", {**new, "sku": "SOFA-1"}, "SKU “SOFA-1”"),
        ("POST", "/api/products", {**new, "sku": " SOFA-1 "}, "SKU “SOFA-1”"),
        ("POST", "/api/products", {**new, "slug": "sofa-da-premium-milano"}, "Slug “sofa-da-premium-milano”"),
        ("PATCH", f"/api/products/{other}", {"sku": "SOFA-1"}, "SKU “SOFA-1”"),
        ("PATCH", f"/api/products/{other}", {"slug": "sofa-da-premium-milano"}, "Slug “sofa-da-premium-milano”"),
    ):
        response = await client.request(method, url, json=data, headers=KEY)
        detail = response.json()["detail"]
        assert response.status_code == 409 and detail["code"] == "in_trash", (method, data)
        assert detail["message"].startswith(f"{label} đang thuộc sản phẩm “Sofa Da Premium Milano” (ID {sofa}) trong Thùng rác.")
        assert "khôi phục" in detail["message"] and detail["products"] == [{"id": sofa, "name": "Sofa Da Premium Milano"}]
    # A hidden product is in the normal list, so it gives the normal message.
    await bulk(client, "restore", ids=[sofa])
    await hide(client, sofa)
    response = await client.post("/api/products", json={**new, "slug": "sofa-da-premium-milano"}, headers=KEY)
    assert (response.status_code, response.json()["detail"]) == (409, "Slug already exists")

    await trash(client, sofa)
    await bulk(client, "erase", ids=[sofa])
    assert (await client.post("/api/products", json={**new, "sku": "SOFA-1", "slug": "sofa-da-premium-milano"}, headers=KEY)).status_code == 201


async def test_hidden_flag_on_the_form(client):
    created = await client.post("/api/products", json={"name": "Ẩn", "slug": "an", "price": 1, "is_hidden": True}, headers=KEY)
    assert created.status_code == 201 and created.json()["is_hidden"] is True
    product_id = created.json()["id"]
    assert (await client.get(f"/api/products/{product_id}")).status_code == 404
    assert (await client.patch(f"/api/products/{product_id}", json={"price": 2}, headers=KEY)).json()["is_hidden"] is True
    assert (await client.patch(f"/api/products/{product_id}", json={"is_hidden": None}, headers=KEY)).status_code == 422
    assert (await client.patch(f"/api/products/{product_id}", json={"is_hidden": False}, headers=KEY)).json()["is_hidden"] is False
    assert (await client.get(f"/api/products/{product_id}")).status_code == 200
