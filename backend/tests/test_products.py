from decimal import Decimal
import pytest
import pytest_asyncio
from httpx import AsyncClient
from sqlalchemy import delete

from app.models.category import Category
from app.models.room import Room
from app.models.product import Product
from app.models.product_room import ProductRoom
from app.models.product_image import ProductImage
from app.core.config import settings

@pytest_asyncio.fixture(autouse=True)
async def seed_test_data(db_session):
    """Seed fresh sample data for each test run."""
    await db_session.execute(delete(ProductRoom))
    await db_session.execute(delete(ProductImage))
    await db_session.execute(delete(Product))
    await db_session.execute(delete(Category))
    await db_session.execute(delete(Room))
    await db_session.commit()

    cat_sofa = Category(name="Sofa", slug="sofa", icon="Sofa", display_order=1)
    cat_ban = Category(name="Bàn", slug="ban", icon="Table", display_order=2)
    cat_den = Category(name="Đèn", slug="den", icon="Lamp", display_order=3)
    db_session.add_all([cat_sofa, cat_ban, cat_den])
    await db_session.flush()

    room_lr = Room(name="Phòng Khách", slug="living-room", icon="Tv", display_order=1)
    room_dr = Room(name="Phòng Ăn", slug="dining-room", icon="Utensils", display_order=2)
    room_br = Room(name="Phòng Ngủ", slug="bedroom", icon="Bed", display_order=3)
    room_off = Room(name="Phòng Làm Việc", slug="office", icon="Briefcase", display_order=4)
    db_session.add_all([room_lr, room_dr, room_br, room_off])
    await db_session.flush()

    p1 = Product(
        name="Sofa Da Premium Milano",
        slug="sofa-da-premium-milano",
        price=Decimal("20000000"),
        category_id=cat_sofa.id,
        sub_category=None,
        description="Sofa da cao cấp",
        specs={"dimensions": "200x90x80"},
        is_new=True,
        is_featured=True,
        is_best_seller=True,
        in_stock=True
    )
    p1.rooms = [room_lr]
    p1.images = [ProductImage(image_url="https://images.unsplash.com/photo-1555041469-a586c61ea9bc", is_primary=True)]

    p2 = Product(
        name="Bàn Ăn Gỗ Sồi Oak",
        slug="ban-an-go-soi-oak",
        price=Decimal("10000000"),
        category_id=cat_ban.id,
        sub_category=None,
        description="Bàn ăn gỗ sồi",
        specs={"material": "Gỗ sồi"},
        is_featured=False,
        is_best_seller=False,
        in_stock=True
    )
    p2.rooms = [room_dr]
    p2.images = [ProductImage(image_url="https://images.unsplash.com/photo-1615066390971-03e4e1c36ddf", is_primary=True)]

    p3 = Product(
        name="Đèn Cây Nordic",
        slug="den-cay-nordic",
        price=Decimal("2000000"),
        category_id=cat_den.id,
        sub_category="lighting",
        description="Đèn cây sang trọng",
        specs={"power": "220V"},
        is_featured=True,
        is_best_seller=False,
        in_stock=True
    )
    p3.rooms = [room_lr, room_br, room_off]
    p3.images = [ProductImage(image_url="https://images.unsplash.com/photo-1507473885765-e6ed057f782c", is_primary=True)]

    db_session.add_all([p1, p2, p3])
    await db_session.commit()

@pytest.mark.asyncio
async def test_health_check(client: AsyncClient):
    response = await client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok", "database": "ok"}

@pytest.mark.asyncio
async def test_get_products_list(client: AsyncClient):
    response = await client.get("/api/products")
    assert response.status_code == 200
    data = response.json()
    assert "items" in data
    assert data["total_items"] == 3
    assert data["page"] == 1
    assert data["limit"] == 12

@pytest.mark.asyncio
async def test_pagination(client: AsyncClient):
    response = await client.get("/api/products?page=1&limit=2")
    assert response.status_code == 200
    data = response.json()
    assert len(data["items"]) == 2
    assert data["limit"] == 2

@pytest.mark.asyncio
async def test_filter_category(client: AsyncClient):
    response = await client.get("/api/products?category=sofa")
    assert response.status_code == 200
    data = response.json()
    assert len(data["items"]) == 1
    assert data["items"][0]["category_slug"] == "sofa"

@pytest.mark.asyncio
async def test_filter_room(client: AsyncClient):
    response = await client.get("/api/products?room=living-room")
    assert response.status_code == 200
    data = response.json()
    assert len(data["items"]) == 2

@pytest.mark.asyncio
async def test_search_by_name(client: AsyncClient):
    response = await client.get("/api/products?search=milano")
    assert response.status_code == 200
    data = response.json()
    assert len(data["items"]) == 1
    assert "Milano" in data["items"][0]["name"]

@pytest.mark.asyncio
async def test_sort_price_asc(client: AsyncClient):
    response = await client.get("/api/products?sort=price_asc")
    assert response.status_code == 200
    data = response.json()
    prices = [float(item["price"]) for item in data["items"]]
    assert prices == sorted(prices)

@pytest.mark.asyncio
async def test_sort_price_desc(client: AsyncClient):
    response = await client.get("/api/products?sort=price_desc")
    assert response.status_code == 200
    data = response.json()
    prices = [float(item["price"]) for item in data["items"]]
    assert prices == sorted(prices, reverse=True)

@pytest.mark.asyncio
async def test_filter_featured(client: AsyncClient):
    response = await client.get("/api/products?featured=true")
    assert response.status_code == 200
    data = response.json()
    assert len(data["items"]) == 2
    for item in data["items"]:
        assert item["is_featured"] is True

@pytest.mark.asyncio
async def test_filter_new_arrivals(client: AsyncClient):
    response = await client.get("/api/products?new_arrival=true")
    assert response.status_code == 200
    items = response.json()["items"]
    assert len(items) == 1
    assert items[0]["is_new"] is True

@pytest.mark.asyncio
async def test_get_product_detail_success(client: AsyncClient):
    list_res = await client.get("/api/products")
    product_id = list_res.json()["items"][0]["id"]

    response = await client.get(f"/api/products/{product_id}")
    assert response.status_code == 200
    data = response.json()
    assert data["id"] == product_id
    assert "name" in data
    assert "is_new" in data

@pytest.mark.asyncio
async def test_get_product_detail_not_found(client: AsyncClient):
    response = await client.get("/api/products/999999")
    assert response.status_code == 404
    assert "not found" in response.json()["detail"].lower()

@pytest.mark.asyncio
async def test_get_categories(client: AsyncClient):
    response = await client.get("/api/categories")
    assert response.status_code == 200
    data = response.json()
    assert len(data) == 3

@pytest.mark.asyncio
async def test_get_rooms(client: AsyncClient):
    response = await client.get("/api/rooms")
    assert response.status_code == 200
    data = response.json()
    assert len(data) == 4

@pytest.mark.asyncio
async def test_write_requires_admin_key(client: AsyncClient):
    assert (await client.post("/api/products", json={"name": "x", "slug": "x", "price": 1})).status_code == 401

@pytest.mark.asyncio
async def test_product_crud(client: AsyncClient, monkeypatch):
    monkeypatch.setattr(settings, "ADMIN_API_KEY", "test-key")
    payload = {"name": "Sofa mới", "slug": "sofa-moi", "price": 100, "category_id": 1, "room_ids": [1], "images": [{"image_url": "https://example.com/a.jpg"}]}
    headers = {"X-Admin-Key": "test-key"}
    created = await client.post("/api/products", json=payload, headers=headers)
    assert created.status_code == 201
    assert created.json()["images"][0]["is_primary"] is True
    product_id = created.json()["id"]
    updated = await client.patch(f"/api/products/{product_id}", json={"name": "Sofa sửa"}, headers=headers)
    assert updated.status_code == 200 and updated.json()["name"] == "Sofa sửa"
    assert (await client.delete(f"/api/products/{product_id}", headers=headers)).status_code == 204
    assert (await client.get(f"/api/products/{product_id}")).status_code == 404

@pytest.mark.asyncio
async def test_product_write_validation_is_atomic(client: AsyncClient, monkeypatch):
    monkeypatch.setattr(settings, "ADMIN_API_KEY", "test-key")
    headers = {"X-Admin-Key": "test-key"}
    payload = {"name": "Invalid", "slug": "invalid-product", "price": 100, "room_ids": [999999]}
    assert (await client.post("/api/products", json=payload, headers=headers)).status_code == 400
    assert (await client.get("/api/products?search=Invalid")).json()["total_items"] == 0

    payload["room_ids"] = []
    payload["images"] = [
        {"image_url": "https://example.com/a.jpg", "is_primary": True},
        {"image_url": "https://example.com/b.jpg", "is_primary": True},
    ]
    assert (await client.post("/api/products", json=payload, headers=headers)).status_code == 422
