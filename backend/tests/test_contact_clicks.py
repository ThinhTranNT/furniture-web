import asyncio
import json
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal

import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.core.config import settings
from app.core.database import Base, get_db
from app.main import app as fastapi_app
from app.models import ContactClick, Product
from app.services import contact_click_service as service

URL = "/api/contact-clicks"
ORIGIN = {"Origin": "http://localhost:3000", "Content-Type": "text/plain;charset=UTF-8"}
ADMIN = {"X-Admin-Key": "test-admin-key"}


def product(slug):
    return Product(name=f"Ghế {slug}", slug=slug, sku=f"SKU-{slug}", price=Decimal("100"))


@pytest.fixture(autouse=True)
def clean_settings(monkeypatch):
    monkeypatch.setattr(settings, "BACKEND_CORS_ORIGINS", "http://localhost:3000/")
    monkeypatch.setattr(settings, "ADMIN_API_KEY", "test-admin-key")
    monkeypatch.setattr(settings, "ADMIN_API_KEY_FILE", None)
    service.click_limiter.reset()
    yield
    service.click_limiter.reset()


@pytest_asyncio.fixture
async def products(db_session):
    await db_session.execute(delete(ContactClick))
    await db_session.execute(delete(Product))
    items = [product("a"), product("b")]
    db_session.add_all(items)
    await db_session.commit()
    return [item.id for item in items]


async def click(client, product_id, channel="whatsapp", language="vi", headers=ORIGIN):
    body = json.dumps({"product_id": product_id, "channel": channel, "language": language})
    return await client.post(URL, content=body, headers=headers)


async def report(client, days=7):
    response = await client.get(f"{URL}/admin", params={"days": days}, headers=ADMIN)
    assert response.status_code == 200
    return response.json()


async def stored(db_session):
    rows = await db_session.execute(
        select(ContactClick.product_id, ContactClick.day, ContactClick.channel, ContactClick.language_code, ContactClick.clicks)
    )
    return sorted(tuple(row) for row in rows)


@pytest.mark.asyncio
async def test_counts_by_product_channel_language_and_ranks(client, db_session, products):
    a, b = products
    for args in [(a, "zalo", "vi"), (b, "whatsapp", "vi"), (b, "whatsapp", "vi"), (b, "whatsapp", "km"), (b, "telegram", "en")]:
        response = await click(client, *args)
        assert response.status_code == 204, response.text
        assert "set-cookie" not in response.headers

    today = service.cambodia_day()
    assert await stored(db_session) == [
        (a, today, "zalo", "vi", 1),
        (b, today, "telegram", "en", 1),
        (b, today, "whatsapp", "km", 1),
        (b, today, "whatsapp", "vi", 2),
    ]
    assert (await report(client))["items"] == [
        {"product_id": b, "name": "Ghế b", "sku": "SKU-b", "is_hidden": False, "whatsapp": 3, "telegram": 1, "zalo": 0, "total": 4},
        {"product_id": a, "name": "Ghế a", "sku": "SKU-a", "is_hidden": False, "whatsapp": 0, "telegram": 0, "zalo": 1, "total": 1},
    ]


def test_table_has_no_visitor_columns():
    assert set(ContactClick.__table__.columns.keys()) == {"product_id", "day", "channel", "language_code", "clicks"}


@pytest.mark.asyncio
async def test_simultaneous_clicks_are_all_counted(tmp_path):
    """Every request gets its own connection, as in production."""
    engine = create_async_engine(f"sqlite+aiosqlite:///{(tmp_path / 'clicks.db').as_posix()}")
    sessions = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    async with sessions() as db:
        item = product("busy")
        db.add(item)
        await db.commit()

    async def own_session():
        async with sessions() as db:
            yield db

    fastapi_app.dependency_overrides[get_db] = own_session
    try:
        async with AsyncClient(transport=ASGITransport(app=fastapi_app), base_url="http://test") as client:
            responses = await asyncio.gather(*(click(client, item.id) for _ in range(20)))
            assert [response.status_code for response in responses] == [204] * 20
            assert (await report(client))["items"][0]["total"] == 20
    finally:
        fastapi_app.dependency_overrides.clear()
        await engine.dispose()


@pytest.mark.asyncio
@pytest.mark.parametrize("body, expected", [
    ({"product_id": 999999, "channel": "zalo", "language": "vi"}, 404),
    ({"product_id": 0, "channel": "zalo", "language": "vi"}, 422),
    ({"product_id": 2**31, "channel": "zalo", "language": "vi"}, 422),
    ({"product_id": "1", "channel": "zalo", "language": "vi"}, 422),
    ({"product_id": 1, "channel": "email", "language": "vi"}, 422),
    ({"product_id": 1, "channel": "zalo", "language": "fr"}, 422),
    ({"product_id": 1, "channel": "zalo"}, 422),
    ({"product_id": 1, "channel": "zalo", "language": "vi", "visitor": "x"}, 422),
    ({"product_id": 1, "channel": "zalo", "language": "vi" + " " * 300}, 413),
])
async def test_rejects_invalid_clicks(client, db_session, products, body, expected):
    assert (await client.post(URL, content=json.dumps(body), headers=ORIGIN)).status_code == expected
    assert await stored(db_session) == []


@pytest.mark.asyncio
async def test_rejects_malformed_body_and_other_origins(client, db_session, products):
    for body in (b"", b"not json", b"[]", b"\xff\xfe"):
        assert (await client.post(URL, content=body, headers=ORIGIN)).status_code == 422
    for headers in ({}, {"Origin": "https://evil.example"}, {"Origin": "null"}):
        assert (await click(client, products[0], headers=headers)).status_code == 403
    assert await stored(db_session) == []


@pytest.mark.asyncio
async def test_minute_and_daily_limits(client, products, monkeypatch):
    a, b = products
    now = 600.0
    monkeypatch.setattr(service.time, "monotonic", lambda: now)
    monkeypatch.setattr(service.click_limiter, "per_product", 2)
    monkeypatch.setattr(service.click_limiter, "per_site", 3)
    codes = [(await click(client, item)).status_code for item in (a, a, a, b, b)]
    assert codes == [204, 204, 429, 204, 429]

    monkeypatch.setattr(service, "DAILY_LIMIT", 3)
    now += 60
    assert [(await click(client, a)).status_code for _ in range(2)] == [204, 429]
    assert {row["product_id"]: row["total"] for row in (await report(client))["items"]} == {a: 3, b: 1}


@pytest.mark.parametrize("utc, expected", [
    (datetime(2026, 12, 31, 16, 59, 59, tzinfo=timezone.utc), date(2026, 12, 31)),
    (datetime(2026, 12, 31, 17, 0, 0, tzinfo=timezone.utc), date(2027, 1, 1)),
])
def test_day_changes_at_midnight_in_cambodia(utc, expected):
    assert service.cambodia_day(utc) == expected


@pytest.mark.asyncio
async def test_click_is_stored_on_the_cambodia_day(client, db_session, products, monkeypatch):
    class Clock(datetime):
        @classmethod
        def now(cls, tz=None):
            return datetime(2026, 12, 31, 17, 0, tzinfo=timezone.utc).astimezone(tz)

    monkeypatch.setattr(service, "datetime", Clock)
    assert (await click(client, products[0])).status_code == 204
    assert [row[1] for row in await stored(db_session)] == [date(2027, 1, 1)]


@pytest.mark.asyncio
async def test_periods_include_today_and_exclude_the_day_before(client, db_session, products):
    today = service.cambodia_day()
    for age in (0, 6, 7, 29, 30, 89, 90):
        db_session.add(ContactClick(product_id=products[0], day=today - timedelta(days=age), channel="zalo", language_code="vi", clicks=1))
    await db_session.commit()
    for days, total in ((7, 2), (30, 4), (90, 6)):
        data = await report(client, days)
        assert data["items"][0]["total"] == total
        assert (data["first_day"], data["last_day"]) == ((today - timedelta(days=days - 1)).isoformat(), today.isoformat())


@pytest.mark.asyncio
async def test_report_needs_the_admin_key_and_a_known_period(client, products):
    for headers in ({}, {"X-Admin-Key": "wrong"}):
        assert (await client.get(f"{URL}/admin", headers=headers)).status_code == 401
    assert (await client.get(f"{URL}/admin", params={"days": 8}, headers=ADMIN)).status_code == 422
