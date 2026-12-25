from decimal import Decimal
import pytest
import pytest_asyncio
from httpx import AsyncClient
from sqlalchemy import delete, select, update

from app.models.category import Category
from app.models.room import Room
from app.models.product import Product
from app.models.product_room import ProductRoom
from app.models.product_image import ProductImage
from app.models.product_translation import ProductTranslation
from app.core.config import settings

@pytest_asyncio.fixture(autouse=True)
async def seed_test_data(db_session):
    """Seed fresh sample data for each test run."""
    await db_session.execute(delete(ProductRoom))
    await db_session.execute(delete(ProductImage))
    await db_session.execute(delete(ProductTranslation))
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
        specs={
            "dimensions": "200x90x80",
            "variants": [{"code": "v1", "price": 20000000, "original_price": 22000000}],
        },
        is_new=True,
        is_featured=True,
        is_best_seller=True,
        in_stock=True
    )
    p1.rooms = [room_lr]
    p1.translations = [
        ProductTranslation(
            language_code="vi",
            name="Sofa Da Premium Milano",
            description="Sofa da cao cấp",
            specs={"warranty": "5 năm", "variant_names": {"v1": "Cỡ lớn"}},
        ),
        ProductTranslation(
            language_code="en",
            name="Premium Milano Leather Sofa",
            description="Premium leather sofa",
            seo_title="Premium sofa",
            seo_description="Premium English description",
            specs={"warranty": "5 years", "variant_names": {"v1": "Large"}},
        ),
    ]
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
    p2.translations = [ProductTranslation(language_code="vi", name="Bàn Ăn Gỗ Sồi Oak", description="Bàn ăn gỗ sồi")]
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
    p3.translations = [ProductTranslation(language_code="vi", name="Đèn Cây Nordic", description="Đèn cây sang trọng")]
    p3.images = [ProductImage(image_url="https://images.unsplash.com/photo-1507473885765-e6ed057f782c", is_primary=True)]

    db_session.add_all([p1, p2, p3])
    await db_session.commit()

@pytest.mark.asyncio
async def test_health_check(client: AsyncClient):
    response = await client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}

    response = await client.get("/ready")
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
    assert "translations" not in data["items"][0]


@pytest.mark.asyncio
async def test_relative_product_images_use_public_media_domain(client: AsyncClient, db_session, monkeypatch):
    await db_session.execute(update(ProductImage).values(image_url="/media/products/example.jpg"))
    await db_session.commit()
    monkeypatch.setattr(settings, "MEDIA_PUBLIC_BASE_URL", "https://media.goldenocean-interior.com")

    response = await client.get("/api/products?limit=1")
    assert response.status_code == 200
    product = response.json()["items"][0]
    expected = "https://media.goldenocean-interior.com/media/products/example.jpg"
    assert product["primary_image_url"] == expected
    assert product["images"][0]["image_url"] == expected

@pytest.mark.asyncio
async def test_admin_products_include_all_translations(client: AsyncClient, monkeypatch):
    monkeypatch.setattr(settings, "ADMIN_API_KEY", "test-key")
    response = await client.get("/api/products/admin", headers={"X-Admin-Key": "test-key"})
    assert response.status_code == 200
    translations = next(item["translations"] for item in response.json()["items"] if "en" in item["translations"])
    assert translations["vi"]["name"] == "Sofa Da Premium Milano"
    assert translations["en"]["name"] == "Premium Milano Leather Sofa"


@pytest.mark.asyncio
async def test_admin_searches_all_translations(client: AsyncClient, monkeypatch):
    monkeypatch.setattr(settings, "ADMIN_API_KEY", "test-key")
    response = await client.get(
        "/api/products/admin?search=leather",
        headers={"X-Admin-Key": "test-key"},
    )
    assert response.status_code == 200
    assert response.json()["total_items"] == 1
    assert response.json()["items"][0]["translations"]["en"]["name"] == "Premium Milano Leather Sofa"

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
async def test_catalog_query_limits_and_literal_wildcards(client: AsyncClient):
    assert (await client.get(f"/api/products?search={'x' * 101}")).status_code == 422
    assert (await client.get("/api/products?sort=drop-table")).status_code == 422
    response = await client.get("/api/products?search=%25")
    assert response.status_code == 200
    assert response.json()["total_items"] == 0

@pytest.mark.asyncio
async def test_english_product_content_and_search(client: AsyncClient):
    response = await client.get("/api/products?lang=en&search=leather")
    assert response.status_code == 200
    items = response.json()["items"]
    assert len(items) == 1
    assert items[0]["name"] == "Premium Milano Leather Sofa"
    assert items[0]["description"] == "Premium leather sofa"
    assert items[0]["specs"]["warranty"] == "5 years"
    assert items[0]["specs"]["variants"][0]["name"] == "Large"

@pytest.mark.asyncio
async def test_khmer_falls_back_to_english_then_vietnamese(client: AsyncClient):
    response = await client.get("/api/products?lang=km&search=leather")
    assert response.status_code == 200
    item = response.json()["items"][0]
    assert item["requested_language"] == "km"
    assert item["language_code"] == "en"
    assert item["is_fallback"] is True
    assert item["name"] == "Premium Milano Leather Sofa"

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
async def test_sort_name_ignores_empty_preferred_translation(client: AsyncClient, db_session):
    products = dict((await db_session.execute(select(Product.name, Product.id))).all())
    await db_session.execute(
        update(ProductTranslation)
        .where(ProductTranslation.product_id == products["Sofa Da Premium Milano"], ProductTranslation.language_code == "en")
        .values(name="Zulu")
    )
    await db_session.execute(
        update(ProductTranslation)
        .where(ProductTranslation.product_id == products["Bàn Ăn Gỗ Sồi Oak"], ProductTranslation.language_code == "vi")
        .values(name="Alpha")
    )
    db_session.add_all([
        ProductTranslation(
            product_id=products["Bàn Ăn Gỗ Sồi Oak"],
            language_code="en",
            name=None,
            description="English details without a name",
        ),
        ProductTranslation(
            product_id=products["Đèn Cây Nordic"],
            language_code="en",
            name="Mike",
        ),
    ])
    await db_session.commit()
    db_session.expire_all()

    response = await client.get("/api/products?lang=en&sort=name")

    assert [item["name"] for item in response.json()["items"]] == ["Alpha", "Mike", "Zulu"]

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
async def test_update_rejects_null_for_required_fields(client: AsyncClient, monkeypatch, db_session):
    monkeypatch.setattr(settings, "ADMIN_API_KEY", "test-key")
    product_id = await db_session.scalar(select(Product.id).where(Product.name == "Sofa Da Premium Milano"))

    for field in ("price", "in_stock", "price_on_request", "is_new", "is_featured", "is_best_seller", "rating"):
        response = await client.patch(
            f"/api/products/{product_id}",
            json={field: None},
            headers={"X-Admin-Key": "test-key"},
        )
        assert response.status_code == 422, field


@pytest.mark.asyncio
async def test_product_create_adds_missing_vietnamese_translation(client: AsyncClient, monkeypatch):
    monkeypatch.setattr(settings, "ADMIN_API_KEY", "test-key")
    response = await client.post(
        "/api/products",
        json={
            "name": "Legacy Vietnamese Name",
            "slug": "legacy-vietnamese-name",
            "price": 100,
            "translations": {"en": {"name": "English Name"}},
        },
        headers={"X-Admin-Key": "test-key"},
    )
    assert response.status_code == 201
    assert response.json()["translations"]["vi"]["name"] == "Legacy Vietnamese Name"

    search = await client.get("/api/products?lang=vi&search=Legacy%20Vietnamese")
    assert search.json()["total_items"] == 1


@pytest.mark.asyncio
async def test_product_create_stores_english_and_khmer_translations(client: AsyncClient, monkeypatch):
    monkeypatch.setattr(settings, "ADMIN_API_KEY", "test-key")
    response = await client.post(
        "/api/products",
        json={
            "name": "Tên tiếng Việt",
            "slug": "ten-tieng-viet",
            "price": 100,
            "specs": {"variants": [{"variant_name": "Bản lớn", "price": 100}]},
            "translations": {
                "en": {
                    "name": "English name",
                    "specs": {"variant_names": {"v1": "Large"}},
                },
                "km": {
                    "name": "ឈ្មោះខ្មែរ",
                    "specs": {"variant_names": {"v1": "ធំ"}},
                },
            },
        },
        headers={"X-Admin-Key": "test-key"},
    )
    assert response.status_code == 201
    product_id = response.json()["id"]
    english = (await client.get(f"/api/products/{product_id}?lang=en")).json()
    khmer = (await client.get(f"/api/products/{product_id}?lang=km")).json()
    assert english["name"] == "English name"
    assert english["slug"] == "ten-tieng-viet"
    assert english["specs"]["variants"][0]["name"] == "Large"
    assert khmer["name"] == "ឈ្មោះខ្មែរ"
    assert khmer["slug"] == "ten-tieng-viet"
    assert khmer["specs"]["variants"][0]["name"] == "ធំ"
    assert "slug" not in response.json()["translations"]["en"]
    assert "variant_name" not in response.json()["specs"]["variants"][0]
    assert (await client.get("/api/products?lang=km&search=ឈ្មោះខ្មែរ")).json()["total_items"] == 1


@pytest.mark.asyncio
async def test_duplicate_sku_and_slug_return_conflict(client: AsyncClient, monkeypatch):
    monkeypatch.setattr(settings, "ADMIN_API_KEY", "test-key")
    headers = {"X-Admin-Key": "test-key"}
    created = await client.post(
        "/api/products",
        json={
            "name": "Unique product",
            "slug": "unique-product",
            "sku": "DUPLICATE-SKU",
            "price": 100,
            "translations": {"en": {"name": "Unique product EN"}},
        },
        headers=headers,
    )
    assert created.status_code == 201

    duplicate_sku = await client.post(
        "/api/products",
        json={"name": "Other product", "slug": "other-product", "sku": "DUPLICATE-SKU", "price": 100},
        headers=headers,
    )
    assert duplicate_sku.status_code == 409

    duplicate_slug = await client.post(
        "/api/products",
        json={
            "name": "Third product",
            "slug": "unique-product",
            "sku": "UNIQUE-SKU",
            "price": 100,
            "translations": {"en": {"name": "Third product EN"}},
        },
        headers=headers,
    )
    assert duplicate_slug.status_code == 409


@pytest.mark.asyncio
async def test_replacing_primary_image_respects_unique_index(client: AsyncClient, monkeypatch, db_session):
    assert "uq_product_images_primary" in {index.name for index in ProductImage.__table__.indexes}
    monkeypatch.setattr(settings, "ADMIN_API_KEY", "test-key")
    product_id = await db_session.scalar(select(Product.id).where(Product.name == "Sofa Da Premium Milano"))

    response = await client.patch(
        f"/api/products/{product_id}",
        json={
            "images": [
                {"image_url": "https://example.com/new-primary.jpg", "is_primary": True},
                {"image_url": "https://example.com/new-secondary.jpg"},
            ]
        },
        headers={"X-Admin-Key": "test-key"},
    )

    assert response.status_code == 200
    assert [image["image_url"] for image in response.json()["images"]] == [
        "https://example.com/new-primary.jpg",
        "https://example.com/new-secondary.jpg",
    ]
    assert sum(image["is_primary"] for image in response.json()["images"]) == 1


@pytest.mark.asyncio
async def test_partial_translation_patch_preserves_unsent_fields(client: AsyncClient, monkeypatch, db_session):
    monkeypatch.setattr(settings, "ADMIN_API_KEY", "test-key")
    product_id = await db_session.scalar(select(Product.id).where(Product.name == "Sofa Da Premium Milano"))

    response = await client.patch(
        f"/api/products/{product_id}",
        json={"translations": {"en": {"name": "Renamed English Sofa"}}},
        headers={"X-Admin-Key": "test-key"},
    )

    assert response.status_code == 200
    english = response.json()["translations"]["en"]
    assert english["name"] == "Renamed English Sofa"
    assert english["description"] == "Premium leather sofa"
    assert "slug" not in english
    assert english["seo_title"] == "Premium sofa"
    assert english["seo_description"] == "Premium English description"
    assert english["specs"] == {"warranty": "5 years", "variant_names": {"v1": "Large"}}

    cleared = await client.patch(
        f"/api/products/{product_id}",
        json={"translations": {"en": {"seo_title": None}}},
        headers={"X-Admin-Key": "test-key"},
    )
    english = cleared.json()["translations"]["en"]
    assert english["seo_title"] is None
    assert english["description"] == "Premium leather sofa"
    assert english["specs"] == {"warranty": "5 years", "variant_names": {"v1": "Large"}}


@pytest.mark.asyncio
async def test_update_rejects_full_null_vietnamese_translation(client: AsyncClient, monkeypatch, db_session):
    monkeypatch.setattr(settings, "ADMIN_API_KEY", "test-key")
    product_id = await db_session.scalar(select(Product.id).where(Product.name == "Sofa Da Premium Milano"))
    fields = [
        "name", "description", "short_description", "material", "color",
        "dimensions_text", "seo_title", "seo_description", "specs",
    ]
    response = await client.patch(
        f"/api/products/{product_id}",
        json={"translations": {"vi": {field: None for field in fields}}},
        headers={"X-Admin-Key": "test-key"},
    )
    assert response.status_code == 422
    current = (await client.get(f"/api/products/{product_id}")).json()
    assert current["name"] == "Sofa Da Premium Milano"
    assert current["slug"] == "sofa-da-premium-milano"


@pytest.mark.asyncio
async def test_update_can_clear_optional_vietnamese_fields(client: AsyncClient, monkeypatch, db_session):
    monkeypatch.setattr(settings, "ADMIN_API_KEY", "test-key")
    product_id = await db_session.scalar(select(Product.id).where(Product.name == "Sofa Da Premium Milano"))
    response = await client.patch(
        f"/api/products/{product_id}",
        json={"translations": {"vi": {"description": None, "material": None, "color": None}}},
        headers={"X-Admin-Key": "test-key"},
    )
    assert response.status_code == 200
    assert response.json()["translations"]["vi"]["name"] == "Sofa Da Premium Milano"
    public = (await client.get(f"/api/products/{product_id}")).json()
    assert public["description"] is None
    assert public["material"] is None
    assert public["color"] is None


@pytest.mark.asyncio
async def test_admin_can_remove_translated_warranty(client: AsyncClient, monkeypatch, db_session):
    monkeypatch.setattr(settings, "ADMIN_API_KEY", "test-key")
    headers = {"X-Admin-Key": "test-key"}
    product_id = await db_session.scalar(select(Product.id).where(Product.name == "Sofa Da Premium Milano"))
    admin_items = (await client.get("/api/products/admin", headers=headers)).json()["items"]
    admin = next(item for item in admin_items if item["id"] == product_id)
    assert "Bảo hành" not in admin["specs"]
    assert admin["translations"]["vi"]["specs"]["warranty"] == "5 năm"
    vi_specs = dict(admin["translations"]["vi"]["specs"])
    del vi_specs["warranty"]

    response = await client.patch(
        f"/api/products/{product_id}",
        json={"specs": admin["specs"], "translations": {"vi": {"specs": vi_specs}}},
        headers=headers,
    )

    assert response.status_code == 200
    public_specs = (await client.get(f"/api/products/{product_id}")).json()["specs"]
    assert "warranty" not in public_specs
    assert public_specs["variants"][0]["name"] == "Cỡ lớn"


@pytest.mark.asyncio
async def test_variant_names_resolve_with_locale_fallback(client: AsyncClient, db_session):
    product_id = await db_session.scalar(select(Product.id).where(Product.name == "Sofa Da Premium Milano"))
    vi = (await client.get(f"/api/products/{product_id}?lang=vi")).json()
    en = (await client.get(f"/api/products/{product_id}?lang=en")).json()
    km = (await client.get(f"/api/products/{product_id}?lang=km")).json()
    assert vi["specs"]["variants"][0]["name"] == "Cỡ lớn"
    assert en["specs"]["variants"][0]["name"] == "Large"
    assert km["specs"]["variants"][0]["name"] == "Large"


@pytest.mark.asyncio
async def test_public_api_redacts_price_on_request(client: AsyncClient, monkeypatch, db_session):
    product = await db_session.scalar(select(Product).where(Product.name == "Sofa Da Premium Milano"))
    product.price_on_request = True
    product.original_price = Decimal("25000000")
    product.specs = {"variants": [{"code": "v1", "price": 22000000, "original_price": 26000000}]}
    await db_session.commit()

    public = (await client.get(f"/api/products/{product.id}")).json()
    assert float(public["price"]) == 0
    assert public["original_price"] is None
    assert public["specs"]["variants"] == [{"code": "v1", "name": "Cỡ lớn"}]

    monkeypatch.setattr(settings, "ADMIN_API_KEY", "test-key")
    admin_items = (
        await client.get("/api/products/admin", headers={"X-Admin-Key": "test-key"})
    ).json()["items"]
    admin = next(item for item in admin_items if item["id"] == product.id)
    assert float(admin["price"]) == 20000000
    assert float(admin["original_price"]) == 25000000
    assert admin["specs"]["variants"][0]["price"] == 22000000


@pytest.mark.asyncio
async def test_saving_variant_prices_keeps_everything_else(client: AsyncClient, monkeypatch):
    monkeypatch.setattr(settings, "ADMIN_API_KEY", "test-key")
    headers = {"X-Admin-Key": "test-key"}
    variants = [
        {"code": "v1", "price": 100, "original_price": 120, "stock_note": "kho A"},
        {"code": 2, "price": 200},
    ]
    names = {"vi": {"v1": "Lớn", "2": "Nhỏ"}, "en": {"v1": "Large", "2": "Small"}, "km": {"v1": "ធំ", "2": "តូច"}}
    created = await client.post(
        "/api/products",
        json={
            "name": "Bàn", "slug": "ban-tuy-chon", "price": 100,
            "specs": {"variants": variants, "legs": 4},
            "translations": {
                code: {"name": code, "specs": {"variant_names": value, "warranty": code}}
                for code, value in names.items()
            },
        },
        headers=headers,
    )
    assert created.status_code == 201
    before = created.json()
    product_id = before["id"]
    assert before["specs"]["variants"] == [variants[0], {"code": "2", "price": 200}]

    # Send back what the admin form sends: the stored specs and translations with new prices.
    specs = before["specs"]
    specs["variants"][0].update(price=150, original_price=None)
    specs["variants"][1].update(price=250, original_price=300)
    updated = await client.patch(
        f"/api/products/{product_id}",
        json={"specs": specs, "translations": before["translations"]},
        headers=headers,
    )
    assert updated.status_code == 200
    after = updated.json()
    assert after["specs"] == {
        "legs": 4,
        "variants": [
            {"code": "v1", "price": 150, "original_price": None, "stock_note": "kho A"},
            {"code": "2", "price": 250, "original_price": 300},
        ],
    }
    assert after["translations"] == before["translations"]
    assert float(after["price"]) == 100

    for code, value in names.items():
        public = (await client.get(f"/api/products/{product_id}?lang={code}")).json()["specs"]
        assert public["warranty"] == code
        assert public["variants"] == [
            {"code": "v1", "price": 150, "original_price": None, "name": value["v1"]},
            {"code": "2", "price": 250, "original_price": 300, "name": value["2"]},
        ]

    await client.patch(f"/api/products/{product_id}", json={"price_on_request": True}, headers=headers)
    for code, value in names.items():
        public = (await client.get(f"/api/products/{product_id}?lang={code}")).json()["specs"]
        assert public["variants"] == [{"code": "v1", "name": value["v1"]}, {"code": "2", "name": value["2"]}]


@pytest.mark.asyncio
@pytest.mark.parametrize("field", ["price", "original_price"])
@pytest.mark.parametrize("value", [-1, 1.5, "abc", 10**15])
async def test_invalid_variant_prices_are_rejected(client: AsyncClient, monkeypatch, field, value):
    monkeypatch.setattr(settings, "ADMIN_API_KEY", "test-key")
    headers = {"X-Admin-Key": "test-key"}
    specs = {"variants": [{"code": "v1", "price": 100, field: value}]}
    payload = {"name": "Bàn", "slug": "gia-sai", "price": 100, "specs": specs}
    assert (await client.post("/api/products", json=payload, headers=headers)).status_code == 422
    created = await client.post("/api/products", json={**payload, "specs": None}, headers=headers)
    assert created.status_code == 201
    response = await client.patch(f"/api/products/{created.json()['id']}", json={"specs": specs}, headers=headers)
    assert response.status_code == 422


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


async def _create(client, slug, **fields):
    response = await client.post(
        "/api/products",
        headers={"X-Admin-Key": "test-key"},
        json={"name": slug, "slug": slug, "price": 100, **fields},
    )
    assert response.status_code == 201, response.text
    return response.json()


@pytest.mark.asyncio
async def test_search_without_accents_by_words_and_by_sku(client: AsyncClient, monkeypatch):
    monkeypatch.setattr(settings, "ADMIN_API_KEY", "test-key")
    await _create(client, "ghe", name="Ghế gỗ sồi", sku="GH-77")
    await _create(client, "ban-cu", name="Tủ bán chạy")

    async def names(search):
        response = await client.get("/api/products", params={"search": search})
        assert response.status_code == 200
        return {item["name"] for item in response.json()["items"]}

    for search in ("ghế", "ghe go", "Ghế sồi", "soi ghe", "gh-77", "ghe\u0302\u0301", "ghế\x00"):
        assert await names(search) == {"Ghế gỗ sồi"}, search
    assert "Tủ bán chạy" in await names("ban chay")
    assert "Tủ bán chạy" not in await names("bàn")


@pytest.mark.asyncio
async def test_price_sort_pages_are_complete_and_hide_private_prices(client: AsyncClient, monkeypatch):
    monkeypatch.setattr(settings, "ADMIN_API_KEY", "test-key")
    for number in range(12):
        await _create(client, f"tie-{number}", sub_category="tie", price=50)
    hidden = [
        (await _create(client, "por-1", sub_category="tie", price=1, price_on_request=True))["id"],
        (await _create(client, "por-2", sub_category="tie", price=99, price_on_request=True))["id"],
        (await _create(client, "zero", sub_category="tie", price=0))["id"],
    ]
    for sort in ("price_asc", "price_desc", "name"):
        ids = []
        for page in range(1, 6):
            response = await client.get(
                "/api/products", params={"sub_category": "tie", "sort": sort, "limit": 3, "page": page}
            )
            ids += [item["id"] for item in response.json()["items"]]
        assert len(ids) == len(set(ids)) == 15
        if sort != "name":
            assert ids[-3:] == sorted(hidden, reverse=True)


@pytest.mark.asyncio
async def test_saving_public_media_urls_keeps_the_stored_path(client: AsyncClient, monkeypatch, db_session):
    monkeypatch.setattr(settings, "ADMIN_API_KEY", "test-key")
    monkeypatch.setattr(settings, "MEDIA_PUBLIC_BASE_URL", "http://localhost:8000")
    product = await _create(client, "media", images=[{"image_url": "/media/products/a.jpg"}])
    url = product["images"][0]["image_url"]
    assert url == "http://localhost:8000/media/products/a.jpg"

    response = await client.patch(
        f"/api/products/{product['id']}",
        headers={"X-Admin-Key": "test-key"},
        json={"images": [{"image_url": url}]},
    )
    assert response.status_code == 200
    stored = await db_session.scalar(
        select(ProductImage.image_url).where(ProductImage.product_id == product["id"])
    )
    assert stored == "/media/products/a.jpg"


@pytest.mark.asyncio
async def test_invalid_values_are_rejected_instead_of_crashing(client: AsyncClient, monkeypatch):
    monkeypatch.setattr(settings, "ADMIN_API_KEY", "test-key")
    headers = {"X-Admin-Key": "test-key"}
    for path in ("/api/products/99999999999", "/api/products?page=99999999999999999999"):
        assert (await client.get(path)).status_code == 422
    assert (await client.delete("/api/products/99999999999", headers=headers)).status_code == 422
    assert (await client.get("/api/products/admin", headers={"X-Admin-Key": "é".encode("latin-1")})).status_code == 401
    for fields in (
        {"price": 10**16}, {"price": 99.5}, {"original_price": 99.5}, {"category_id": 10**11},
        {"name": "a\x00b"}, {"specs": {"a": ["\x00"]}},
    ):
        body = {"name": "n", "slug": "bad", "price": 1, **fields}
        assert (await client.post("/api/products", headers=headers, json=body)).status_code == 422, fields


@pytest.mark.asyncio
async def test_sku_is_trimmed_and_blank_sku_is_empty(client: AsyncClient, monkeypatch):
    monkeypatch.setattr(settings, "ADMIN_API_KEY", "test-key")
    assert (await _create(client, "sku-1", sku=" GH-1 "))["sku"] == "GH-1"
    assert (await _create(client, "sku-2", sku=" "))["sku"] is None
    assert (await _create(client, "sku-3", sku=""))["sku"] is None


@pytest.mark.asyncio
async def test_product_without_translation_does_not_break_the_catalogue(client: AsyncClient, db_session):
    db_session.add(Product(name="Chưa dịch", slug="no-translation", price=1))
    await db_session.commit()
    response = await client.get("/api/products")
    assert response.status_code == 200
    assert "Chưa dịch" in [item["name"] for item in response.json()["items"]]
