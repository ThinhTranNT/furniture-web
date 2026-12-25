import io
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import pytest
import pytest_asyncio
from PIL import Image, PngImagePlugin
from sqlalchemy import select

from app.core.config import Settings, settings
from app.models import Product, ProductImage
from app.services import photo_file, photo_service, photo_storage
from app.services.photo_match import match_names
from tests.test_products import seed_test_data  # noqa: F401  (autouse fixture)

BASE = "/api/products/admin/photos"
KEY = {"X-Admin-Key": "test-key"}
R2 = {"R2_ACCOUNT_ID": "acc", "R2_ACCESS_KEY_ID": "id", "R2_SECRET_ACCESS_KEY": "secret", "R2_BUCKET": "shop"}


@pytest.fixture(autouse=True)
def media(monkeypatch, tmp_path):
    """Local storage in a temporary folder, whatever the developer's own .env says."""
    folder = tmp_path / "media"
    folder.mkdir()
    monkeypatch.setattr(settings, "ADMIN_API_KEY", "test-key")
    monkeypatch.setattr(settings, "PRODUCT_MEDIA_DIR", str(folder))
    for name in (*R2, "R2_ACCESS_KEY_ID_FILE", "R2_SECRET_ACCESS_KEY_FILE"):
        monkeypatch.setattr(settings, name, "")
    return folder


@pytest_asyncio.fixture
async def product(db_session):
    item = await db_session.scalar(select(Product).order_by(Product.id))
    item.sku = "SF-01"
    await db_session.commit()
    return item.id


def photo(kind="JPEG", size=(60, 40), color="red", mode="RGB", **options) -> bytes:
    output = io.BytesIO()
    Image.new(mode, size, color).save(output, kind, **options)
    return output.getvalue()


def url(number: int) -> str:
    return f"/media/products/{number:032x}.jpg"


async def upload(client, content):
    return await client.post(BASE, content=content, headers=KEY)


async def attach(client, product_id, urls, mode="add", sku="SF-01"):
    return await client.post(f"{BASE}/attach", headers=KEY, json={
        "product_id": product_id, "sku": sku, "mode": mode, "urls": urls,
    })


async def stored(db_session, product_id):
    rows = await db_session.execute(
        select(ProductImage.image_url, ProductImage.is_primary)
        .where(ProductImage.product_id == product_id).order_by(ProductImage.display_order)
    )
    return [tuple(row) for row in rows]


# --- the file itself ---

@pytest.mark.parametrize("kind", ["JPEG", "PNG", "WEBP"])
def test_photos_are_re_encoded(kind):
    content, extension, content_type = photo_file.clean_photo(photo(kind))
    assert (extension, content_type) == ("jpg", "image/jpeg")
    assert Image.open(io.BytesIO(content)).size == (60, 40)


def test_location_camera_and_comments_are_removed_and_the_photo_is_turned():
    exif = Image.Exif()
    exif[0x0112] = 6  # turned 90 degrees
    exif[0x010F] = "SECRETCAM"
    exif.get_ifd(0x8825)[1] = "N"
    exif.get_ifd(0x8825)[2] = (11.0, 33.0, 0.0)
    source = photo(exif=exif, comment=b"SECRETCOMMENT", xmp=b"<x>SECRETXMP</x>")
    assert b"SECRETCAM" in source and b"SECRETCOMMENT" in source and b"SECRETXMP" in source
    content, *_ = photo_file.clean_photo(source)
    result = Image.open(io.BytesIO(content))
    assert result.size == (40, 60)
    assert not result.getexif() and "comment" not in result.info and b"SECRET" not in content

    text = PngImagePlugin.PngInfo()
    text.add_text("Location", "SECRETTEXT")
    transparent = photo("PNG", mode="RGBA", color=(255, 0, 0, 0), pnginfo=text, exif=exif)
    content, extension, _ = photo_file.clean_photo(transparent)
    assert extension == "webp" and b"SECRET" not in content and b"EXIF" not in content
    assert Image.open(io.BytesIO(content)).convert("RGBA").getpixel((0, 0))[3] == 0


def test_large_photos_are_shrunk_and_odd_modes_accepted():
    content, *_ = photo_file.clean_photo(photo(size=(3000, 1500)))
    assert Image.open(io.BytesIO(content)).size == (2000, 1000)
    for mode, color in (("CMYK", (0, 0, 0, 0)), ("L", 9), ("P", 0), ("LA", (9, 255)), ("I;16", 9)):
        kind = "JPEG" if mode == "CMYK" else "PNG"
        assert photo_file.clean_photo(photo(kind, mode=mode, color=color))[1] == "jpg", mode


@pytest.mark.parametrize("content, message", [
    (b"", "trống"),
    (b"<svg onload=alert(1)>", "Không đọc được"),
    (b"\xff\xd8\xff\xe0" + b"junk" * 50, "Không đọc được"),
    (photo(size=(400, 400))[:-600], "Không đọc được"),
    (photo("GIF"), "Không đọc được"),
    (photo("TIFF"), "Không đọc được"),
    (b"\0\0\0\x18ftypheic\0\0\0\0mif1heic", "HEIC"),
    (photo("PNG", size=(5000, 5000), mode="1", color=0), "kích thước quá lớn"),
    (photo("PNG", size=(20000, 20000), mode="1", color=0), "kích thước quá lớn"),
], ids=["empty", "svg", "junk", "truncated", "gif", "tiff", "heic", "25-megapixels", "bomb"])
def test_bad_photos_are_refused(content, message):
    with pytest.raises(photo_file.PhotoFileError, match=message):
        photo_file.clean_photo(content)


# --- names ---

SKUS = ["SF", "SF-1", "SF_2024", "GHE-01-2", "00123", "Bàn Ăn", "abc", "ABC", "x-1", "X", "A.B", "a+b(c)"]


@pytest.mark.parametrize("name, expected", [
    ("SF.jpg", ("SF", -1)),
    ("SF-2.jpg", ("SF", 2)),
    ("SF_03.PNG", ("SF", 3)),
    ("SF-1.jpg", ("SF-1", -1)),          # an exact SKU wins over photo 1 of SF
    ("SF-1-1.jpg", ("SF-1", 1)),
    ("SF_2024.jpg", ("SF_2024", -1)),
    ("SF_2024_7.webp", ("SF_2024", 7)),
    ("GHE-01-2.jpg", ("GHE-01-2", -1)),
    ("GHE-01-2-3.jpg", ("GHE-01-2", 3)),
    ("ghe-01-2_4.jpg", ("GHE-01-2", 4)),
    ("00123.jpg", ("00123", -1)),
    ("Ba\u0300n A\u0306n-1.jpg", ("Bàn Ăn", 1)),
    ("ABC-1.jpg", ("ABC", 1)),
    ("A.B-1.jpg", ("A.B", 1)),
    ("a+b(c)-1.jpg", ("a+b(c)", 1)),
])
def test_names_that_match(name, expected):
    [match] = match_names([name], SKUS)
    assert (match.status, match.sku, match.order) == ("matched", *expected)


@pytest.mark.parametrize("name", ["GHE-01.jpg", "123.jpg", "SF-20240101.jpg", "SF 1.jpg", "SF-.jpg", "SF-1a.jpg", "-1.jpg", ".jpg", "IMG_0001.jpg"])
def test_names_that_do_not_match(name):
    [match] = match_names([name], SKUS)
    assert (match.status, match.sku) == ("unmatched", None)


def test_real_ambiguity_is_never_guessed():
    # Abc is neither abc nor ABC; X-1 is x-1 in other letters, or photo 1 of X.
    assert [item.status for item in match_names(["Abc.jpg", "Abc-1.jpg", "X-1.jpg"], SKUS)] == ["ambiguous"] * 3
    matches = match_names(["SF-3.jpg", "SF_3.png", "SF-03.jpg", "SF-4.jpg", "00123.jpg", "00123.jpg"], SKUS)
    assert [item.status for item in matches] == ["ambiguous"] * 3 + ["matched"] + ["ambiguous"] * 2
    assert "SF_3.png" in matches[0].message
    [match] = match_names(["SF-1.jpg"], SKUS)
    assert "ảnh số 1 của SKU SF" in match.message


# --- the API ---

@pytest.mark.asyncio
async def test_admin_key_is_required(client, media):
    for path, options in (("", {"content": photo()}), ("/match", {"json": {"names": ["a.jpg"]}}), ("/attach", {"json": {}})):
        for headers in ({}, {"X-Admin-Key": "wrong"}):
            assert (await client.post(BASE + path, headers=headers, **options)).status_code == 401
    assert not list(media.iterdir())


@pytest.mark.asyncio
async def test_upload_to_the_local_folder(client, media):
    first, second = await upload(client, photo()), await upload(client, photo())
    assert first.status_code == 201
    names = {response.json()["url"].removeprefix("/media/products/") for response in (first, second)}
    assert len(names) == 2 and {path.name for path in media.iterdir()} == names
    assert (await upload(client, b"not a photo")).status_code == 400
    too_large = await upload(client, b"\xff\xd8" + b"0" * photo_file.MAX_PHOTO_BYTES)
    assert too_large.status_code == 413 and "1,8 MB" in too_large.json()["detail"]
    assert len(list(media.iterdir())) == 2


def test_local_storage_never_overwrites(media):
    storage = photo_storage.get_storage()
    storage.save("a.jpg", b"first", "image/jpeg")
    with pytest.raises(photo_storage.StorageError):
        storage.save("a.jpg", b"second", "image/jpeg")
    assert (media / "a.jpg").read_bytes() == b"first"


@pytest.mark.asyncio
async def test_no_usable_storage_is_explained_and_admin_still_works(client, media, monkeypatch):
    monkeypatch.setattr(settings, "PRODUCT_MEDIA_DIR", str(media / "missing"))
    response = await upload(client, photo())
    assert response.status_code == 503 and "chưa cấu hình" in response.json()["detail"]
    body = (await client.post(f"{BASE}/match", json={"names": ["a.jpg"]}, headers=KEY)).json()
    assert "chưa cấu hình" in body["storage_problem"]
    assert (await client.get("/api/products/admin", headers=KEY)).status_code == 200

    monkeypatch.setattr(settings, "PRODUCT_MEDIA_DIR", str(media))
    monkeypatch.setattr(photo_storage.os, "access", lambda *_: False)
    assert "chỉ cho đọc" in (await upload(client, photo())).json()["detail"]


@pytest.fixture
def fake_r2(monkeypatch):
    """A tiny S3 look-alike on this computer; real R2 is never contacted."""
    received, answers = [], []

    class Handler(BaseHTTPRequestHandler):
        def do_PUT(self):
            body = self.rfile.read(int(self.headers["Content-Length"]))
            status = answers.pop(0) if answers else 200
            received.append((self.path, dict(self.headers), body, status))
            self.send_response(status)
            self.send_header("Content-Length", "0")
            self.end_headers()

        def log_message(self, *_):
            pass

    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    monkeypatch.setattr(photo_storage, "r2_endpoint", lambda _: f"http://127.0.0.1:{server.server_port}")
    monkeypatch.setattr(settings, "MEDIA_PUBLIC_BASE_URL", "https://media.example.com")
    for name, value in R2.items():
        monkeypatch.setattr(settings, name, value)
    yield received, answers
    server.shutdown()
    server.server_close()


@pytest.mark.asyncio
async def test_upload_to_r2(client, media, fake_r2):
    received, answers = fake_r2
    response = await upload(client, photo())
    assert response.status_code == 201, response.text
    [(path, headers, body, _)] = received
    assert path == "/shop" + response.json()["url"]
    assert headers["Content-Type"] == "image/jpeg" and "Credential=id/" in headers["Authorization"]
    assert Image.open(io.BytesIO(body)).format == "JPEG"
    assert not list(media.iterdir())

    answers.append(403)
    refused = await upload(client, photo())
    assert refused.status_code == 502 and "R2" in refused.json()["detail"]
    assert (await upload(client, photo())).status_code == 201


@pytest.mark.asyncio
async def test_half_configured_r2_does_not_fall_back(client, media, fake_r2, monkeypatch, tmp_path):
    monkeypatch.setattr(settings, "R2_SECRET_ACCESS_KEY_FILE", str(tmp_path / "not-created"))
    response = await upload(client, photo())
    assert response.status_code == 503 and "R2_SECRET_ACCESS_KEY" in response.json()["detail"]
    assert not list(media.iterdir()) and not fake_r2[0]

    secret = tmp_path / "secret"
    secret.write_text("from-file\n", encoding="utf-8")
    monkeypatch.setattr(settings, "R2_SECRET_ACCESS_KEY_FILE", str(secret))
    assert (await upload(client, photo())).status_code == 201


def test_empty_r2_secret_files_mean_local_storage(media, monkeypatch, tmp_path):
    for name in ("R2_ACCESS_KEY_ID_FILE", "R2_SECRET_ACCESS_KEY_FILE"):
        monkeypatch.setattr(settings, name, str(tmp_path / "not-created"))
    assert isinstance(photo_storage.get_storage(), photo_storage.LocalStorage)
    assert Settings(_env_file=None).R2_PREFIX == "media/products"


@pytest.mark.asyncio
async def test_match_reports_products(client, product):
    response = await client.post(f"{BASE}/match", json={"names": ["SF-01.jpg", "SF-01-2.png", "zz.jpg"]}, headers=KEY)
    body = response.json()
    assert [item["status"] for item in body["items"]] == ["matched", "matched", "unmatched"]
    assert body["items"][1] | {"product_name": ""} == {
        "status": "matched", "sku": "SF-01", "order": 2, "message": "",
        "product_id": product, "product_name": "", "image_count": 1,
    }
    assert body["storage_problem"] == ""
    too_many = await client.post(f"{BASE}/match", json={"names": ["a.jpg"] * 501}, headers=KEY)
    assert too_many.status_code == 422


@pytest.mark.asyncio
async def test_add_keeps_old_photos_and_a_retry_restores_the_order(client, product, db_session):
    [(old, _)] = await stored(db_session, product)
    # Photo 2 failed the first time; the retry sends the complete set.
    assert (await attach(client, product, [url(1), url(3)])).json() == {"image_count": 3}
    for _ in range(2):
        assert (await attach(client, product, [url(1), url(2), url(3)])).json() == {"image_count": 4}
    assert await stored(db_session, product) == [(old, True), (url(1), False), (url(2), False), (url(3), False)]


@pytest.mark.asyncio
async def test_replace_and_refusals(client, product, db_session):
    assert (await attach(client, product, [url(2), url(1)], "replace")).status_code == 200
    expected = [(url(2), True), (url(1), False)]
    assert await stored(db_session, product) == expected
    assert (await attach(client, product, [url(5)], sku="OTHER")).status_code == 409
    assert (await attach(client, 999999, [url(5)])).status_code == 404
    full = await attach(client, product, [url(n) for n in range(10, 59)])
    assert full.status_code == 409 and "tối đa 50" in full.json()["detail"]
    for bad in ("/media/products/../x.jpg", "https://evil.example/a.jpg", "/media/products/a.jpg", url(1) + "\n"):
        assert (await attach(client, product, [bad])).status_code == 422, bad
    assert (await attach(client, product, [url(7), url(7)])).status_code == 422
    assert await stored(db_session, product) == expected


@pytest.mark.asyncio
async def test_failed_save_keeps_the_old_photos(client, product, db_session, monkeypatch):
    before = await stored(db_session, product)

    async def broken(db, changes):
        for item, _ in changes:
            item.images = []
        await db.flush()
        raise photo_service.PhotoConflict("lỗi giữa chừng")

    monkeypatch.setattr(photo_service.ProductService, "replace_images", broken)
    assert (await attach(client, product, [url(1)], "replace")).status_code == 409
    assert await stored(db_session, product) == before


# --- hidden and trashed products ---

@pytest.mark.asyncio
async def test_a_trashed_sku_is_named_and_never_matched(client, product, db_session):
    second = await db_session.scalar(select(Product).where(Product.id != product).order_by(Product.id))
    second.sku = "SF-01-2"
    await db_session.commit()
    names = ["SF-01-2.jpg", "sf-01-2_3.jpg", "SF-01-1.jpg"]

    async def matched():
        items = (await client.post(f"{BASE}/match", json={"names": names}, headers=KEY)).json()["items"]
        return [(item["status"], item["sku"], item["product_id"]) for item in items], items[0]["message"]

    assert (await matched())[0] == [("matched", "SF-01-2", second.id), ("matched", "SF-01-2", second.id), ("matched", "SF-01", product)]
    await client.delete(f"/api/products/{second.id}", headers=KEY)
    statuses, message = await matched()
    # SF-01-2.jpg could also be read as photo 2 of SF-01: it must not end up there.
    assert statuses == [("in_trash", "SF-01-2", None), ("in_trash", "SF-01-2", None), ("matched", "SF-01", product)]
    assert message.startswith(f"SKU SF-01-2 đang ở Thùng rác (sản phẩm “{second.name}”)")


@pytest.mark.asyncio
@pytest.mark.parametrize("mode", ["add", "replace"])
async def test_a_product_trashed_after_the_preview_is_refused(client, product, db_session, mode):
    before = await stored(db_session, product)
    await client.delete(f"/api/products/{product}", headers=KEY)
    refused = await attach(client, product, [url(1)], mode)
    assert refused.status_code == 409 and "SKU SF-01 đã vào Thùng rác" in refused.json()["detail"]
    assert await stored(db_session, product) == before


@pytest.mark.asyncio
async def test_hidden_products_still_get_photos(client, product, db_session):
    await client.patch(f"/api/products/{product}", json={"is_hidden": True}, headers=KEY)
    [item] = (await client.post(f"{BASE}/match", json={"names": ["SF-01.jpg"]}, headers=KEY)).json()["items"]
    assert (item["status"], item["product_id"], item["image_count"]) == ("matched", product, 1)
    assert (await attach(client, product, [url(1)])).json() == {"image_count": 2}
    assert (await client.get(f"/api/products/{product}")).status_code == 404


@pytest.mark.asyncio
async def test_photos_and_the_hidden_flag_are_saved_together(client, media):
    address = (await upload(client, photo())).json()["url"]
    data = {"name": "Ghế", "slug": "ghe", "price": 5, "images": [{"image_url": address, "is_primary": True}], "is_hidden": True}
    created = await client.post("/api/products", json=data, headers=KEY)
    assert created.status_code == 201 and created.json()["is_hidden"] is True
    other = (await upload(client, photo(color="blue"))).json()["url"]
    changed = await client.patch(f"/api/products/{created.json()['id']}", headers=KEY, json={
        "images": [{"image_url": other, "is_primary": True}, {"image_url": address}], "is_hidden": False,
    })
    assert changed.json()["is_hidden"] is False
    assert {image["image_url"].removeprefix(settings.MEDIA_PUBLIC_BASE_URL) for image in changed.json()["images"]} == {address, other}


@pytest.mark.asyncio
async def test_erasing_a_product_leaves_photo_files_alone(client, product, db_session, media):
    address = (await upload(client, photo())).json()["url"]
    file = media / address.rpartition("/")[2]
    content = file.read_bytes()
    await attach(client, product, [address], "replace")
    await client.delete(f"/api/products/{product}", headers=KEY)
    request = {"action": "erase", "ids": [product]}
    shown = (await client.post("/api/products/admin/bulk/preview", json=request, headers=KEY)).json()
    erased = await client.post("/api/products/admin/bulk/apply", json={**request, "fingerprint": shown["fingerprint"]}, headers=KEY)
    assert erased.json() == {"count": 1} and await stored(db_session, product) == []
    assert file.read_bytes() == content
