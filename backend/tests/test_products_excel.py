import io
import re
import zipfile
from datetime import datetime
from pathlib import Path

import pytest
import pytest_asyncio
from openpyxl import Workbook, load_workbook
from sqlalchemy import select

from app.core.config import settings
from app.models import Category, Product, ProductImage, ProductRoom, ProductTranslation
from app.services import excel_file, excel_service
from tests.test_products import seed_test_data  # noqa: F401  (autouse fixture)

pytestmark = pytest.mark.asyncio
BASE = "/api/products/admin/excel"
KEY = {"X-Admin-Key": "test-key"}
HEADING = {column.key: column.heading for column in excel_file.COLUMNS}


@pytest.fixture(autouse=True)
def admin_key(monkeypatch):
    monkeypatch.setattr(settings, "ADMIN_API_KEY", "test-key")


@pytest_asyncio.fixture
async def ids(db_session):
    products = list((await db_session.execute(select(Product).order_by(Product.id))).scalars())
    for product, sku in zip(products, ("SOFA-1", "00123", None)):
        product.sku = sku
    await db_session.commit()
    return [product.id for product in products]


def save(book) -> bytes:
    output = io.BytesIO()
    book.save(output)
    return output.getvalue()


def xlsx(*rows, keys=None, edit=None) -> bytes:
    """A workbook with one dict per row; keys become the Vietnamese headings."""
    keys = keys or list(dict.fromkeys(key for row in rows for key in row))
    book = Workbook()
    sheet = book.active
    sheet.append([HEADING.get(key, key) for key in keys])
    for row in rows:
        sheet.append([row.get(key) for key in keys])
    if edit:
        edit(sheet)
    return save(book)


async def preview(client, content, action="import"):
    response = await client.post(f"{BASE}/{action}/preview", content=content, headers=KEY)
    assert response.status_code == 200, response.text
    return response.json()


async def apply(client, content, fingerprint, action="import"):
    return await client.post(f"{BASE}/{action}/apply?fingerprint={fingerprint}", content=content, headers=KEY)


async def run(client, content, action="import"):
    shown = await preview(client, content, action)
    assert shown["errors"] == [] and shown["fingerprint"], shown
    response = await apply(client, content, shown["fingerprint"], action)
    assert response.status_code == 200, response.text
    return response.json()


async def errors(client, content, action="import"):
    shown = await preview(client, content, action)
    assert shown["fingerprint"] is None
    return " | ".join(f"{e['row']} {e['column']}: {e['message']}" for e in shown["errors"])


async def dump(db):
    """Every stored value, timestamps included."""
    result = {}
    for model in (Product, ProductTranslation, ProductImage, ProductRoom):
        rows = (await db.execute(select(model.__table__))).mappings()
        result[model.__tablename__] = sorted((dict(row) for row in rows), key=repr)
    return result


async def admin(client, product_id):
    items = (await client.get("/api/products/admin?limit=100", headers=KEY)).json()["items"]
    return next(item for item in items if item["id"] == product_id)


async def test_every_endpoint_requires_the_admin_key(client):
    for method, path in (
        ("GET", "template"), ("GET", "export"), ("POST", "delete/export"),
        ("POST", "import/preview"), ("POST", "delete/preview"),
        ("POST", f"import/apply?fingerprint={'0' * 64}"), ("POST", f"delete/apply?fingerprint={'0' * 64}"),
    ):
        for headers in ({}, {"X-Admin-Key": "wrong"}):
            assert (await client.request(method, f"{BASE}/{path}", headers=headers, content=b"x")).status_code == 401, path


async def test_export_then_import_changes_nothing(client, db_session, ids):
    product = await db_session.get(Product, ids[0])
    product.original_price, product.sub_category, product.rating = 25000000, "sofa-bed", 4.7
    translations = {item.language_code: item for item in (await db_session.execute(
        select(ProductTranslation).where(ProductTranslation.product_id == ids[0]))).scalars()}
    translations["vi"].description = "  =HYPERLINK(\"http://x\")\r\nDòng hai\x0b "
    translations["vi"].material = "-5 lớp"
    translations["en"].description = "@SUM(1)"
    db_session.add(ProductTranslation(product_id=ids[1], language_code="km", name="តុ"))
    db_session.add(ProductImage(product_id=ids[0], image_url="https://old.example.com/a b.jpg", display_order=1))
    db_session.add(ProductImage(product_id=ids[0], image_url="/media/products/a.jpg", display_order=2))
    await db_session.commit()
    before = await dump(db_session)

    exported = (await client.get(f"{BASE}/export", headers=KEY)).content
    shown = await preview(client, exported)
    assert shown["counts"] == {"add": 0, "update": 0, "same": 3, "delete": 0, "not_found": 0, "errors": 0}
    assert shown["fingerprint"] is None and shown["warnings"] == []
    # Also through a full load and save, as a spreadsheet program would do.
    assert (await preview(client, save(load_workbook(io.BytesIO(exported)))))["counts"]["same"] == 3
    assert await dump(db_session) == before


async def test_exported_text_is_never_a_formula(client, db_session, ids):
    texts = ["=1+1", "+1", "-1", "@A1", "=cmd|'/c calc'!A1"]
    for text in texts:
        await run(client, xlsx({"id": ids[1], "material_vi": None}, edit=lambda sheet: _set_text(sheet, "B2", text)))
        exported = (await client.get(f"{BASE}/export", headers=KEY)).content
        assert b"<f>" not in zipfile.ZipFile(io.BytesIO(exported)).read("xl/worksheets/sheet1.xml")
        sheet = load_workbook(io.BytesIO(exported))[excel_file.SHEET_NAME]
        column = [cell.value for cell in sheet[1]].index(HEADING["material_vi"])
        cell = next(row[column] for row in sheet.iter_rows(min_row=2) if row[0].value == ids[1])
        assert (cell.value, cell.data_type, cell.quotePrefix) == (text, "s", True)


def _set_text(sheet, address, text):
    sheet[address] = text
    sheet[address].data_type = "s"


async def test_add_products_with_the_single_form_rules(client, db_session, ids):
    content = xlsx({
        "sku": " NEW-1 ", "name_vi": "Ghế Đẩu", "name_en": "Stool", "name_km": "កៅអី", "price": 120, "original_price": "150",
        "category": "sofa", "sub_category": "Sofa giường", "rooms": "phòng khách; bedroom", "in_stock": "Không",
        "is_new": "x", "images": "/media/products/b.jpg\nhttps://images.unsplash.com/c", "warranty_vi": "2 năm",
        "color_en": "Red", "dimensions_text_vi": 90, "rating": "4,5",
    }, {"name_vi": "Ghế đẩu", "price": 0})
    shown = await preview(client, content)
    assert shown["counts"]["add"] == 2 and any("Dòng 3" in item for item in shown["warnings"])
    assert (await run(client, content))["add"] == 2

    found = (await client.get("/api/products/admin?search=NEW-1", headers=KEY)).json()["items"][0]
    assert (found["sku"], found["slug"], found["price"], found["original_price"]) == ("NEW-1", "ghe-dau", "120", "150")
    assert (found["category_slug"], found["sub_category"], found["rating"]) == ("sofa", "sofa-bed", 4.5)
    assert sorted(found["room_slugs"]) == ["bedroom", "living-room"]
    assert (found["in_stock"], found["is_new"], found["is_featured"]) == (False, True, False)
    assert [(image["image_url"], image["is_primary"]) for image in found["images"]] == [
        ("/media/products/b.jpg", True), ("https://images.unsplash.com/c", False)]
    assert found["translations"]["vi"]["specs"] == {"warranty": "2 năm"}
    assert found["translations"]["vi"]["dimensions_text"] == "90" and found["dimensions"] == "90"
    assert found["translations"]["en"]["color"] == "Red" and found["translations"]["km"]["name"] == "កៅអី"
    slugs = set((await db_session.execute(select(Product.slug))).scalars())
    assert "ghe-dau-2" in slugs


async def test_update_leaves_blank_and_missing_cells_alone(client, db_session, ids):
    db_session.expunge_all()
    before = await admin(client, ids[0])
    content = xlsx(
        {"id": ids[0], "price": 999, "name_vi": None, "color_en": "Blue"},
        {"sku": "00123", "price": None, "category": "Đèn"},
    )
    shown = await preview(client, content)
    assert shown["counts"]["update"] == 2
    assert {"field": HEADING["price"], "old": "20000000", "new": "999"} in shown["items"][0]["changes"]
    assert any("tùy chọn" in warning for warning in shown["warnings"])
    await run(client, content)

    after = await admin(client, ids[0])
    before["translations"]["en"]["color"] = "Blue"
    expected = {**before, "price": "999", "updated_at": after["updated_at"]}
    assert after == expected
    second = await admin(client, ids[1])
    assert (second["category_slug"], second["sku"], float(second["price"])) == ("den", "00123", 10_000_000)
    assert len((await dump(db_session))["products"]) == 3


async def test_clear_marker(client, ids):
    await run(client, xlsx({"id": ids[0], "category": "[trống]", "rooms": "[Trống]", "images": "[trống]", "description_vi": "[trống]", "warranty_en": "[trống]"}))
    product = await admin(client, ids[0])
    assert product["category_id"] is None and product["rooms"] == [] and product["images"] == []
    assert product["translations"]["vi"]["description"] is None
    assert product["translations"]["en"]["specs"] == {"variant_names": {"v1": "Large"}}
    assert product["specs"]["variants"][0]["price"] == 20000000
    found = await errors(client, xlsx({"id": ids[0], "name_vi": "[trống]", "price": "[trống]", "in_stock": "[trống]"}))
    assert found.count("Không thể xóa trống") == 3


async def test_images_are_replaced_and_warranty_keeps_variant_names(client, ids):
    await run(client, xlsx({"id": ids[0], "images": "/media/products/z.jpg", "warranty_vi": "9 năm"}))
    product = await admin(client, ids[0])
    assert [image["image_url"] for image in product["images"]] == ["/media/products/z.jpg"]
    assert product["translations"]["vi"]["specs"] == {"warranty": "9 năm", "variant_names": {"v1": "Cỡ lớn"}}


async def test_one_bad_row_blocks_every_row(client, db_session, ids):
    before = await dump(db_session)
    content = xlsx({"sku": "OK-1", "name_vi": "Tốt", "price": 5}, {"sku": "BAD", "name_vi": "Xấu", "price": 1.5}, {"id": ids[0], "price": 7})
    assert await errors(client, content) == "3 C – Giá bán (USD): Phải là số nguyên, không có phần lẻ."
    assert (await apply(client, content, "0" * 64)).status_code == 409
    assert await dump(db_session) == before


async def test_failure_while_writing_rolls_everything_back(client, db_session, ids, monkeypatch):
    before = await dump(db_session)
    content = xlsx({"sku": "A", "name_vi": "Một", "price": 5}, {"id": ids[0], "price": 7, "images": "/media/products/n.jpg"})
    shown = await preview(client, content)

    async def fail(db, changes):
        await db.flush()
        raise RuntimeError("disk full")

    monkeypatch.setattr(excel_service.ProductService, "replace_images", fail)
    with pytest.raises(RuntimeError):
        await apply(client, content, shown["fingerprint"])
    assert await dump(db_session) == before


async def test_applying_twice_never_duplicates(client, db_session, ids):
    content = xlsx({"sku": "TWICE", "name_vi": "Có mã", "price": 5}, {"name_vi": "Không mã", "price": 5})
    fingerprint = (await preview(client, content))["fingerprint"]
    assert (await apply(client, content, fingerprint)).status_code == 200
    second = await apply(client, content, fingerprint)
    assert second.status_code == 409 and "xem trước lại" in second.json()["detail"]
    assert len((await dump(db_session))["products"]) == 5


async def test_stale_preview_and_other_files_are_refused(client, ids):
    content = xlsx({"id": ids[0], "price": 7})
    fingerprint = (await preview(client, content))["fingerprint"]
    assert (await apply(client, xlsx({"id": ids[0], "price": 8}), fingerprint)).status_code == 409
    assert (await apply(client, content, fingerprint, "delete")).status_code == 409
    await client.patch(f"/api/products/{ids[0]}", json={"color": "Đỏ"}, headers=KEY)
    assert (await apply(client, content, fingerprint)).status_code == 409
    assert float((await admin(client, ids[0]))["price"]) == 20_000_000
    assert (await apply(client, content, "nonsense")).status_code == 422


async def test_wrong_and_duplicate_keys_are_errors(client, ids):
    found = await errors(client, xlsx(
        {"id": ids[0], "sku": "00123", "price": 1},  # another product's SKU
        {"id": ids[1], "sku": "UNKNOWN", "price": 1},  # not this product's SKU
        {"id": 999999, "price": 1},
        {"sku": "N", "name_vi": "N", "price": 1},
        {"sku": "N", "name_vi": "N", "price": 1},
        {"id": ids[2], "price": 1},
        {"id": ids[2], "price": 2},
        {"id": "abc", "price": 2},
    ))
    for expected in ("2 B – SKU: ID và SKU không khớp", "3 B – SKU: ID và SKU không khớp", "4 A – ID: Không tìm thấy", "6 B – SKU: SKU “N” bị trùng với dòng 5", "8 A – ID: ID", "9 A – ID: Phải là số nguyên"):
        assert expected in found, (expected, found)
    assert "cùng chỉ một sản phẩm" in await errors(client, xlsx({"id": ids[0], "price": 1}, {"sku": "SOFA-1", "price": 2}))
    assert "bị trùng với dòng 2" in await errors(client, xlsx({"sku": "SOFA-1", "price": 2}, {"id": ids[0], "price": 1}))


async def test_sku_can_be_added_but_not_changed(client, ids):
    await run(client, xlsx({"id": ids[2], "sku": "DEN-1"}))
    assert (await admin(client, ids[2]))["sku"] == "DEN-1"
    assert "không khớp" in await errors(client, xlsx({"id": ids[2], "sku": "DEN-2"}))


async def test_values_are_checked_like_the_single_form(client, ids):
    found = await errors(client, xlsx({
        "sku": "X" * 101, "name_vi": "x" * 256, "price": "1.500", "original_price": -1, "category": "Xe hơi", "rooms": "Phòng Khách; Gara",
        "in_stock": "có thể", "images": "https://evil.example.com/a.jpg", "rating": 6,
    }))
    for text in ("Giá bán (USD): Phải là số nguyên viết liền", "Không được là số âm", "Không có danh mục “Xe hơi”", "Không có phòng “Gara”", "Chỉ ghi Có hoặc Không", "Ảnh thứ 1 không dùng được", "từ 0 đến 5"):
        assert text in found, text
    found = await errors(client, xlsx({"sku": "X" * 101, "name_vi": "x" * 256, "price": 10 ** 16, "color_en": "c" * 101}))
    assert found.count("Quá dài") == 3 and "Số quá lớn" in found
    assert "tiếng Việt): Bắt buộc" in await errors(client, xlsx({"sku": "Y", "name_en": "Only English", "price": 1}))
    assert "không thuộc danh mục “Đèn”" in await errors(client, xlsx({"id": ids[0], "category": "Đèn", "sub_category": "Sofa giường"}))
    assert "Slug này đã được dùng" in await errors(client, xlsx({"id": ids[0], "slug": "den-cay-nordic"}))


async def test_numeric_skus_and_leading_zeros(client, ids):
    def padded(sheet):
        sheet["A2"].number_format = "00000"

    assert (await preview(client, xlsx({"sku": 123, "price": 1}, edit=padded)))["counts"]["update"] == 1
    assert "số 0 ở đầu" in await errors(client, xlsx({"sku": 123, "price": 1}))
    assert "số 0 ở đầu" in await errors(client, xlsx({"sku": 123}), "delete")
    await run(client, xlsx({"sku": 77001, "name_vi": "Số", "price": 1}, {"sku": 77002.0, "name_vi": "Số hai", "price": "$20"}))
    assert (await preview(client, xlsx({"sku": "77001", "price": 1}, {"sku": "77002", "price": 20})))["counts"]["same"] == 2
    found = await errors(client, xlsx({"sku": 1234567890123456, "name_vi": "a", "price": 1}, {"sku": datetime(2026, 1, 2), "name_vi": "a", "price": 1}))
    assert "làm tròn" in found and "ngày giờ" in found


async def test_messy_sheets(client, ids):
    def messy(sheet):
        sheet.insert_rows(1, 2)
        sheet["A1"] = "BẢNG GIÁ THÁNG 12"
        sheet.merge_cells("A1:D1")
        sheet["D3"] = "Ghi chú"
        sheet["D4"] = "gọi khách"
        sheet["A900"] = "   "

    content = xlsx({"mã hàng": "SOFA-1", "GIÁ BÁN": 5, "Tên": None}, {}, {"mã hàng": "00123", "GIÁ BÁN": "6"}, edit=messy)
    shown = await preview(client, content)
    assert shown["counts"]["update"] == 2 and "Ghi chú" in shown["warnings"][0]

    def merged(sheet):
        sheet.merge_cells("B2:B3")

    assert "bị gộp" in await errors(client, xlsx({"id": ids[0], "price": 1}, {"id": ids[1]}, edit=merged))
    assert "không có tiêu đề" in await errors(client, xlsx({"id": ids[0], "price": 1}, edit=lambda sheet: sheet.__setitem__("C2", "?")))
    assert "xuất hiện hai lần" in await errors(client, xlsx({"id": ids[0], "price": 1, "giá": 2}))
    for content in (xlsx({"price": 1}), xlsx({"foo": 1})):
        assert (await client.post(f"{BASE}/import/preview", content=content, headers=KEY)).status_code == 400


def with_cached_value(content: bytes, value: str) -> bytes:
    """openpyxl never stores a formula's result, so add one the way Excel does."""
    output = io.BytesIO()
    with zipfile.ZipFile(io.BytesIO(content)) as source, zipfile.ZipFile(output, "w") as target:
        for item in source.infolist():
            data = source.read(item)
            if item.filename == "xl/worksheets/sheet1.xml":
                data = re.sub(rb"</f><v\s*/>|</f><v></v>", b"</f><v>" + value.encode() + b"</v>", data)
            target.writestr(item, data)
    return output.getvalue()


async def test_formulas_use_the_saved_result_or_fail(client, ids):
    content = xlsx({"id": ids[0], "price": "=100*1.1"})
    assert "chưa có kết quả" in await errors(client, content)
    await run(client, with_cached_value(content, "110.00000000000001"))
    assert (await admin(client, ids[0]))["price"] == "110"


async def test_template_example_is_never_imported(client, ids):
    content = (await client.get(f"{BASE}/template", headers=KEY)).content
    book = load_workbook(io.BytesIO(content))
    guide = [cell for row in book[excel_file.GUIDE_NAME].iter_rows(values_only=True) for cell in row]
    assert {"Sofa", "sofa", "Phòng Khách", "living-room", "Bộ bàn ăn"} <= set(guide)
    sheet = book[excel_file.SHEET_NAME]
    assert [cell.value for cell in sheet[1]] == list(HEADING.values())
    for change in (None, ("A2", None), ("B2", "REAL"), ("C2", "Tên thật")):
        if change:
            sheet[change[0]] = change[1]
        if change and change[0] == "C2":
            break  # only once ID, SKU and name were all replaced is it a real row
        shown = await preview(client, save(book))
        assert shown["example_rows"] == [2] and shown["counts"]["add"] == 0 and shown["errors"] == []
    empty = await preview(client, content, "delete")
    assert empty["counts"]["delete"] == 0 and empty["errors"] == [] and empty["fingerprint"] is None


async def test_delete_only_what_the_file_names(client, db_session, ids):
    before = await dump(db_session)
    content = xlsx({"id": ids[0]}, {"sku": "00123", "price": "bỏ qua"}, {"sku": "GONE"}, {"id": 999999})
    shown = await preview(client, content, "delete")
    assert (shown["counts"]["delete"], shown["counts"]["not_found"], shown["total_products"]) == (2, 2, 3)
    assert [item["value"] for item in shown["not_found"]] == ["GONE", "999999"]
    backup = await client.post(f"{BASE}/delete/export", content=content, headers=KEY)
    sheet = load_workbook(io.BytesIO(backup.content))[excel_file.SHEET_NAME]
    assert [row[0] for row in sheet.iter_rows(min_row=2, values_only=True)] == ids[:2]

    assert (await apply(client, content, shown["fingerprint"], "delete")).json()["delete"] == 2
    left = await dump(db_session)
    assert {row["id"] for row in left["products"] if row["trashed_at"]} == set(ids[:2])
    assert {name: left[name] for name in left if name != "products"} == {name: before[name] for name in left if name != "products"}
    again = await preview(client, content, "delete")
    assert again["counts"]["delete"] == 0 and [item["value"] for item in again["not_found"]][:2] == [f"{ids[0]}, đã ở Thùng rác", "00123, đã ở Thùng rác"]
    assert (await apply(client, content, shown["fingerprint"], "delete")).status_code == 409


async def test_delete_errors(client, db_session, ids):
    before = await dump(db_session)
    found = await errors(client, xlsx({"id": ids[0], "sku": "00123"}, {"name_vi": "chỉ có tên"}, {"id": ids[1]}, {"id": ids[1]}), "delete")
    assert "2 B – SKU: ID và SKU không khớp" in found and "3 : Dòng này không có ID và SKU" in found and "5 A – ID: ID" in found
    content = xlsx({"id": ids[0]})
    fingerprint = (await preview(client, content, "delete"))["fingerprint"]
    await client.patch(f"/api/products/{ids[0]}", json={"name": "Đổi tên"}, headers=KEY)
    assert (await apply(client, content, fingerprint, "delete")).status_code == 409
    assert len((await dump(db_session))["products"]) == len(before["products"])


async def test_import_never_deletes_missing_products(client, db_session, ids):
    await run(client, xlsx({"id": ids[0], "price": 3}))
    assert len((await dump(db_session))["products"]) == 3


async def test_trashed_products_block_an_import_and_are_offered_back(client, db_session, ids):
    assert (await client.delete(f"/api/products/{ids[1]}", headers=KEY)).status_code == 204
    before = await dump(db_session)
    for row, text in (
        ({"id": ids[1], "price": 5}, "ID này đang thuộc sản phẩm “Bàn Ăn Gỗ Sồi Oak”"),
        ({"sku": "00123", "price": 5}, "SKU này đang thuộc"),
        ({"sku": "00123", "name_vi": "Mới", "price": 5}, "SKU này đang thuộc"),
        ({"id": ids[2], "sku": "00123"}, "SKU “00123” đang thuộc"),
        ({"sku": "NEW", "name_vi": "Mới", "price": 5, "slug": "ban-an-go-soi-oak"}, "Slug này đang thuộc"),
    ):
        shown = await preview(client, xlsx(row))
        assert shown["fingerprint"] is None and len(shown["errors"]) == 1, row
        assert text in shown["errors"][0]["message"] and "Thùng rác. Hãy khôi phục" in shown["errors"][0]["message"], row
        assert [item["id"] for item in shown["in_trash"]] == [ids[1]]
    assert await dump(db_session) == before

    # A slug made from the name steps around the trashed one instead of failing.
    await run(client, xlsx({"sku": "NEW", "name_vi": "Bàn Ăn Gỗ Sồi Oak", "price": 5}))
    assert "ban-an-go-soi-oak-2" in {row["slug"] for row in (await dump(db_session))["products"]}


async def test_import_is_refused_when_a_product_was_trashed_after_the_preview(client, db_session, ids):
    content = xlsx({"id": ids[0], "price": 7}, {"id": ids[1], "price": 8})
    fingerprint = (await preview(client, content))["fingerprint"]
    await client.delete(f"/api/products/{ids[1]}", headers=KEY)
    before = await dump(db_session)
    assert (await apply(client, content, fingerprint)).status_code == 409
    assert await dump(db_session) == before


async def test_hidden_column(client, ids):
    await run(client, xlsx({"id": ids[0], "is_hidden": "Có"}, {"sku": "H-1", "name_vi": "Ẩn sẵn", "price": 5, "is_hidden": "x"}, {"sku": "H-2", "name_vi": "Hiện", "price": 5}))
    assert (await admin(client, ids[0]))["is_hidden"] is True
    # Blank and missing cells leave it hidden.
    await run(client, xlsx({"id": ids[0], "is_hidden": None, "price": 6}))
    await run(client, xlsx({"id": ids[0], "price": 7}))
    assert (await admin(client, ids[0]))["is_hidden"] is True
    public = (await client.get("/api/products?limit=100")).json()["items"]
    assert {item["sku"] for item in public} == {"00123", None, "H-2"}
    assert "Không thể xóa trống" in await errors(client, xlsx({"id": ids[0], "is_hidden": "[trống]"}))
    await run(client, xlsx({"id": ids[0], "is_hidden": "Không"}))
    assert (await client.get(f"/api/products/{ids[0]}")).status_code == 200


async def test_export_has_hidden_but_not_trashed_products(client, ids):
    await client.patch(f"/api/products/{ids[0]}", json={"is_hidden": True}, headers=KEY)
    await client.delete(f"/api/products/{ids[1]}", headers=KEY)
    exported = (await client.get(f"{BASE}/export", headers=KEY)).content
    rows = list(load_workbook(io.BytesIO(exported))[excel_file.SHEET_NAME].iter_rows(values_only=True))
    column = rows[0].index(HEADING["is_hidden"])
    assert {row[0]: row[column] for row in rows[1:]} == {ids[0]: "Có", ids[2]: "Không"}
    assert (await preview(client, exported))["counts"]["same"] == 2


async def test_limits_and_file_types(client, monkeypatch):
    async def status(content, action="import"):
        response = await client.post(f"{BASE}/{action}/preview", content=content, headers=KEY)
        return response.status_code, response.json()["detail"]

    code, detail = await status(b"x" * (excel_file.MAX_FILE_BYTES + 1))
    assert code == 413 and "1,8 MB" in detail
    rows = [{"sku": f"S{number}", "name_vi": "a", "price": 1} for number in range(excel_file.MAX_ROWS + 1)]
    code, detail = await status(xlsx(*rows))
    assert code == 413 and "1500 dòng" in detail
    assert (await status(xlsx(*rows), "delete"))[0] == 413
    assert (await preview(client, xlsx(*rows[:-1])))["counts"]["add"] == excel_file.MAX_ROWS

    bomb = io.BytesIO()
    with zipfile.ZipFile(bomb, "w", zipfile.ZIP_DEFLATED) as package:
        package.writestr("[Content_Types].xml", "spreadsheetml.sheet.main+xml")
        package.writestr("xl/worksheets/sheet1.xml", b" " * (excel_file.MAX_UNPACKED_BYTES + 1))
    code, detail = await status(bomb.getvalue())
    assert code == 413 and "giải nén" in detail

    macro = io.BytesIO()
    with zipfile.ZipFile(macro, "w") as package:
        package.writestr("[Content_Types].xml", "application/vnd.ms-excel.sheet.macroEnabled.main+xml")
    for content in (b"", b"id,sku\n1,2", b"\xd0\xcf\x11\xe0" + b"0" * 600, macro.getvalue(), xlsx({"id": 1})[:900]):
        assert (await status(content))[0] == 400


async def test_lists_match_the_frontend():
    root = Path(__file__).resolve().parents[2] / "frontend" / "lib"
    constants = (root / "constants.ts").read_text(encoding="utf-8").split("SUB_CATEGORIES = [")[1].split("];")[0]
    assert re.findall(r'slug: "(.*?)", label: "(.*?)", category: "(.*?)"', constants) == excel_service.SUB_CATEGORIES
    hosts = (root / "image-hosts.mjs").read_text(encoding="utf-8").split("EXTERNAL_IMAGE_HOSTS = [")[1].split("]")[0]
    assert re.findall(r"'(.*?)'", hosts) == excel_service.EXTERNAL_IMAGE_HOSTS
