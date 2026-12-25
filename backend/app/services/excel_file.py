"""Read and write the product workbook. Nothing here touches the database."""
import io
import logging
import re
import unicodedata
import zipfile
from dataclasses import dataclass, field
from datetime import date, datetime, time, timedelta
from decimal import Decimal, InvalidOperation

from openpyxl import Workbook, load_workbook
from openpyxl.cell import Cell, WriteOnlyCell
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import column_index_from_string, get_column_letter
from openpyxl.worksheet.datavalidation import DataValidation

from app.services.product_service import fold_accents

logger = logging.getLogger("excel")

# Caddy refuses bodies over 2,000,000 bytes, and the upload adds a little of its own.
MAX_FILE_BYTES = 1_800_000
MAX_ROWS = 1500
MAX_UNPACKED_BYTES = 40_000_000
MAX_ENTRIES = 1000
MAX_COLUMNS = 100
HEADER_SEARCH_ROWS = 10
TOO_LARGE = "File quá lớn (tối đa 1,8 MB). Hãy chia thành nhiều file, hoặc xóa các cột không cần sửa."
EXCEL_MAX_ROW = 1_048_576
EXCEL_MAX_TEXT = 32_767

SHEET_NAME = "Sản phẩm"
GUIDE_NAME = "Hướng dẫn"
CLEAR_TEXT = "[trống]"
CLEAR = object()
EXAMPLE_ID = "VÍ DỤ"
EXAMPLE_SKU = "VI-DU-001"
EXAMPLE_NAME = "[VÍ DỤ] Sofa băng Milano"

LANGUAGES = {"vi": "tiếng Việt", "en": "tiếng Anh", "km": "tiếng Khmer"}


class ExcelFileError(ValueError):
    """The whole file is unusable; the message is shown to the shop owner."""

    def __init__(self, message: str, status_code: int = 400):
        super().__init__(message)
        self.status_code = status_code


@dataclass(frozen=True)
class Column:
    key: str
    heading: str
    kind: str
    help: str
    width: int = 18
    aliases: tuple[str, ...] = ()


def _translated(key, heading, help_text, width, aliases=()):
    return [
        Column(
            f"{key}_{code}", f"{heading} ({label})", "text", help_text, width,
            (heading, *aliases) if code == "vi" else (),
        )
        for code, label in LANGUAGES.items()
    ]


COLUMNS = [
    Column("id", "ID", "id", "Mã số do website cấp, có sẵn trong file “Xuất Excel”. Để trống khi thêm sản phẩm mới. Không tự điền.", 10),
    Column("sku", "SKU", "text", "Mã hàng của shop. Khi không có ID, website dùng SKU để tìm sản phẩm. Không đổi được SKU đang có bằng Excel (sửa trong form từng sản phẩm).", 18, ("mã SKU", "mã hàng", "mã sản phẩm", "mã SP")),
    *_translated("name", "Tên sản phẩm", "Tên tiếng Việt là bắt buộc khi thêm mới. Tối đa 255 ký tự.", 36, ("tên",)),
    Column("price", "Giá bán (USD)", "whole", "Số nguyên, viết liền, ví dụ 1500. Bắt buộc khi thêm mới; nhập 0 để hiển thị “Liên hệ”.", 14, ("giá bán", "giá")),
    Column("original_price", "Giá trước giảm (USD)", "whole", "Chỉ nhập khi sản phẩm đang giảm giá. Số nguyên.", 16, ("giá trước giảm", "giá gốc")),
    Column("category", "Danh mục", "text", "Ghi đúng tên hoặc mã ở bảng danh mục bên dưới.", 16),
    Column("sub_category", "Danh mục con", "text", "Ghi đúng tên hoặc mã, và phải thuộc danh mục đã chọn.", 26),
    Column("rooms", "Phòng phù hợp", "text", "Một hoặc nhiều phòng, cách nhau bằng dấu chấm phẩy: Phòng Khách; Phòng Ngủ", 28, ("phòng",)),
    Column("in_stock", "Còn hàng", "flag", "Có hoặc Không. Sản phẩm mới để trống là Có.", 12),
    Column("price_on_request", "Liên hệ để báo giá", "flag", "Có hoặc Không. Sản phẩm mới để trống là Không.", 12),
    Column("is_new", "Mới", "flag", "Nhãn “Mới”: Có hoặc Không.", 10, ("hàng mới",)),
    Column("is_featured", "Nổi bật", "flag", "Nhãn “Nổi bật”: Có hoặc Không.", 10),
    Column("is_best_seller", "Bán chạy", "flag", "Nhãn “Bán chạy”: Có hoặc Không.", 10),
    Column("is_hidden", "Ẩn", "flag", "Có là ẩn khỏi website (khách không thấy, vẫn còn trong trang quản trị). Sản phẩm mới để trống là Không.", 10, ("ẩn sản phẩm", "đang ẩn")),
    Column("images", "URL ảnh", "text", "Mỗi dòng trong ô là một ảnh (nhấn Alt+Enter để xuống dòng); dòng đầu là ảnh đại diện. Chỉ dùng ảnh từ máy chủ media của shop, images.unsplash.com hoặc static.wixstatic.com. Khi sửa ô này, danh sách mới thay toàn bộ danh sách cũ.", 50, ("ảnh", "hình ảnh", "link ảnh")),
    *_translated("description", "Mô tả", "Tối đa 20.000 ký tự.", 50),
    *_translated("short_description", "Mô tả ngắn", "Tối đa 1.000 ký tự.", 36),
    *_translated("material", "Chất liệu", "Tối đa 5.000 ký tự.", 28),
    *_translated("color", "Màu sắc", "Tối đa 100 ký tự.", 18, ("màu",)),
    *_translated("dimensions_text", "Kích thước", "Tối đa 255 ký tự.", 24),
    *_translated("warranty", "Bảo hành", "Tối đa 100 ký tự.", 16),
    Column("rating", "Đánh giá", "rating", "Số từ 0 đến 5. Sản phẩm mới để trống là 5.", 10),
    Column("slug", "Slug", "text", "Đường dẫn không dấu của sản phẩm. Để trống khi thêm mới thì website tự tạo từ tên.", 30, ("đường dẫn",)),
    *_translated("seo_title", "SEO title", "Tối đa 255 ký tự.", 28),
    *_translated("seo_description", "SEO description", "Tối đa 1.000 ký tự.", 36),
]
BY_KEY = {column.key: column for column in COLUMNS}


def heading_key(value) -> str:
    text = fold_accents(unicodedata.normalize("NFC", str(value)))
    return re.sub(r"[^a-z0-9]", "", text)


HEADINGS = {
    heading_key(name): column.key
    for column in COLUMNS
    for name in (column.heading, column.key, *column.aliases)
}

_UNWRITABLE = re.compile("[\x00-\x08\x0b\x0c\x0e-\x1f\ud800-\udfff\ufffe\uffff]")


def clean_text(value) -> str:
    """The form text takes after a trip through Excel, so both sides compare equal."""
    text = str(value).replace("_x000D_", "").replace("\r\n", "\n").replace("\r", "\n")
    return _UNWRITABLE.sub("", text).strip()


# --- Reading -----------------------------------------------------------------


@dataclass
class Row:
    number: int
    values: dict  # column key -> value or CLEAR; a blank cell has no entry
    sku_is_number: bool = False
    unreadable: set = field(default_factory=set)  # columns already reported as errors


@dataclass
class Sheet:
    columns: dict = field(default_factory=dict)  # column key -> letter
    rows: list[Row] = field(default_factory=list)
    errors: list[dict] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    example_rows: list[int] = field(default_factory=list)

    def error(self, row: int | None, key: str | None, message: str):
        column = ""
        if key:
            letter = self.columns.get(key)
            column = f"{letter} – {BY_KEY[key].heading}" if letter else BY_KEY[key].heading
        self.errors.append({"row": row, "column": column, "message": message})


def _check_package(content: bytes):
    if len(content) > MAX_FILE_BYTES:
        raise ExcelFileError(TOO_LARGE, 413)
    if content[:4] == b"\xd0\xcf\x11\xe0":
        raise ExcelFileError("File là loại .xls cũ hoặc có đặt mật khẩu. Hãy bỏ mật khẩu và lưu lại dạng .xlsx.")
    try:
        with zipfile.ZipFile(io.BytesIO(content)) as package:
            entries = package.infolist()
            # zipfile never returns more than the declared size, so this bounds real memory use.
            if len(entries) > MAX_ENTRIES or sum(item.file_size for item in entries) > MAX_UNPACKED_BYTES:
                raise ExcelFileError("Nội dung file quá lớn sau khi giải nén. Hãy chia thành nhiều file nhỏ hơn.", 413)
            types = package.read("[Content_Types].xml")
    except ExcelFileError:
        raise
    except Exception as exc:
        raise ExcelFileError("Đây không phải file Excel .xlsx hợp lệ.") from exc
    if b"spreadsheetml.sheet.main+xml" not in types:
        raise ExcelFileError("Chỉ nhận file .xlsx (không nhận .xlsm, .xls hay .csv).")


def _is_blank(value) -> bool:
    return value is None or (isinstance(value, str) and not value.strip())


def _header(row) -> dict[int, str]:
    found = {}
    for index, cell in enumerate(row):
        if isinstance(cell.value, str) and (key := HEADINGS.get(heading_key(cell.value))):
            found[index] = key
    return found


def _convert(cell, column: Column):
    """Turn one non-blank cell into the column's type, or raise ValueError in Vietnamese."""
    value = cell.value
    if cell.data_type == "e":
        raise ValueError(f"Ô đang báo lỗi công thức ({value}).")
    if isinstance(value, (datetime, date, time, timedelta)):
        raise ValueError("Excel đã đổi ô này thành ngày giờ. Hãy định dạng ô là Text rồi nhập lại.")
    if isinstance(value, str) and heading_key(value) == "trong" and value.strip().startswith("["):
        return CLEAR
    if column.kind == "flag":
        if isinstance(value, bool):
            return value
        text = heading_key(value)
        if text in {"co", "x", "yes", "true", "1", "dung"}:
            return True
        if text in {"khong", "no", "false", "0", "sai"}:
            return False
        raise ValueError("Chỉ ghi Có hoặc Không.")
    if isinstance(value, bool):
        raise ValueError("Ô chứa giá trị TRUE/FALSE, không hợp lệ cho cột này.")
    if column.kind == "text":
        if isinstance(value, str):
            return clean_text(value)
        if abs(value) >= 1e15:
            raise ValueError("Số quá dài nên Excel đã làm tròn. Hãy định dạng ô là Text rồi nhập lại.")
        text = str(int(value)) if float(value).is_integer() else str(value)
        # A number shown as 00123 through a cell format is meant as 00123.
        if re.fullmatch(r"0+", cell.number_format or ""):
            text = text.zfill(len(cell.number_format))
        return text
    if column.kind == "rating":
        try:
            number = float(str(value).strip().replace(",", "."))
        except ValueError:
            number = -1
        if not 0 <= number <= 5:
            raise ValueError("Phải là số từ 0 đến 5.")
        return number
    if isinstance(value, str):
        text = value.replace("\u00a0", " ").strip()
        text = re.sub(r"^\$\s*|\s*(\$|USD)$", "", text, flags=re.IGNORECASE)
        # 1.500 may mean 1500 or 1.5, so a grouped number is refused rather than guessed.
        if not re.fullmatch(r"-?\d+(\.0{1,2})?", text):
            raise ValueError("Phải là số nguyên viết liền, không có dấu chấm hay phẩy, ví dụ 1500.")
        value = text
    try:
        number = Decimal(str(value))
    except InvalidOperation:
        raise ValueError("Phải là số nguyên, ví dụ 1500.") from None
    whole = number.to_integral_value()
    if abs(number - whole) > Decimal("0.000001"):  # formulas leave tiny rounding noise
        raise ValueError("Phải là số nguyên, không có phần lẻ.")
    if whole < 0:
        raise ValueError("Không được là số âm.")
    return int(whole)


def _is_example(values: dict, id_text: str) -> bool:
    name = values.get("name_vi")
    return (
        heading_key(id_text) == heading_key(EXAMPLE_ID)
        or values.get("sku") == EXAMPLE_SKU
        or (isinstance(name, str) and name.upper().startswith("[VÍ DỤ]"))
    )


def _sheet_xml(content: bytes, sheet) -> bytes:
    with zipfile.ZipFile(io.BytesIO(content)) as package:
        return package.read(sheet._worksheet_path.lstrip("/"))


def _iter_rows(sheet):
    sheet.reset_dimensions()  # the declared size may be missing or wrong
    return sheet.iter_rows(max_row=EXCEL_MAX_ROW, max_col=MAX_COLUMNS)


def _find_table(book):
    """Pick the one sheet that has product headings, and its heading row."""
    found = []
    for sheet in book.worksheets:
        if heading_key(sheet.title) == heading_key(GUIDE_NAME):
            continue
        best = (0, None, {})
        for number, row in enumerate(_iter_rows(sheet), start=1):
            if number > HEADER_SEARCH_ROWS:
                break
            header = _header(row)
            if len(set(header.values())) > best[0]:
                best = (len(set(header.values())), number, header)
        if best[0]:
            found.append((sheet, best[1], best[2]))
    named = [item for item in found if item[0].title == SHEET_NAME]
    found = named or found
    if not found:
        raise ExcelFileError("Không tìm thấy dòng tiêu đề (ID, SKU, Tên sản phẩm…) trong 10 dòng đầu. Hãy dùng file mẫu.")
    if len(found) > 1:
        names = ", ".join(f"“{item[0].title}”" for item in found)
        raise ExcelFileError(f"File có nhiều trang tính sản phẩm: {names}. Hãy chỉ giữ lại một trang.")
    return found[0]


def read_workbook(content: bytes, only: tuple[str, ...] | None = None) -> Sheet:
    """Parse an uploaded file. `only` limits which columns are looked at (used by delete)."""
    _check_package(content)
    try:
        return _read(content, only)
    except ExcelFileError:
        raise
    except Exception as exc:
        # A damaged workbook can fail anywhere inside the parser.
        logger.warning("Unreadable workbook: %s", type(exc).__name__)
        raise ExcelFileError("Không đọc được file. File có thể bị hỏng; hãy mở bằng Excel và lưu lại dạng .xlsx.") from exc


def _read(content: bytes, only) -> Sheet:
    book = load_workbook(io.BytesIO(content), read_only=True, data_only=True, keep_links=False)
    source, header_number, header = _find_table(book)
    xml = _sheet_xml(content, source)
    formula_rows = iter(())
    if re.search(rb"<(?:\w+:)?f[\s/>]", xml):
        # Values come from Excel's last calculation; this second pass spots formulas without one.
        formulas = load_workbook(io.BytesIO(content), read_only=True, keep_links=False)
        formula_rows = _iter_rows(formulas[source.title])

    result = Sheet()
    keys: dict[int, str] = {}
    for index, key in header.items():
        if only and key not in only:
            continue
        if key in result.columns:
            result.error(header_number, key, f"Cột này xuất hiện hai lần (cột {result.columns[key]} và {get_column_letter(index + 1)}). Hãy bỏ bớt một cột.")
            continue
        keys[index] = key
        result.columns[key] = get_column_letter(index + 1)
    if not {"id", "sku"} & set(result.columns):
        raise ExcelFileError("File phải có cột ID hoặc cột SKU để nhận ra sản phẩm. Hãy kiểm tra lại dòng tiêu đề.")

    unlabelled: set[int] = set()
    previous = None
    for number, row in enumerate(_iter_rows(source), start=1):
        formula_row = next(formula_rows, None)
        if row is previous:  # the reader repeats one object for a gap of missing rows
            continue
        previous = row
        if number < header_number:
            continue
        if number == header_number:
            if not only:
                for index, cell in enumerate(row):
                    if index not in header and not _is_blank(cell.value):
                        result.warnings.append(
                            f"Cột {get_column_letter(index + 1)} “{clean_text(cell.value)[:60]}” không có trong file mẫu nên bị bỏ qua."
                        )
            blank_headings = {index for index, cell in enumerate(row) if _is_blank(cell.value)}
            continue

        filled = {index for index, cell in enumerate(row) if not _is_blank(cell.value)}
        if formula_row:
            filled |= {index for index, cell in enumerate(formula_row) if cell.data_type == "f"}
        if not filled:
            continue
        unlabelled |= filled & blank_headings

        item = Row(number, {})
        problems = []
        id_text = ""
        for index in sorted(filled & set(keys)):
            key, cell = keys[index], row[index]
            if key == "id":
                id_text = str(cell.value)
            if _is_blank(cell.value):
                problems.append((key, "Ô có công thức nhưng chưa có kết quả. Hãy mở file bằng Excel, lưu lại, hoặc dán dạng giá trị."))
                continue
            try:
                value = _convert(cell, BY_KEY[key])
            except ValueError as exc:
                problems.append((key, str(exc)))
                continue
            if value != "":
                item.values[key] = value
            if key == "sku":
                item.sku_is_number = not isinstance(cell.value, str)
        if _is_example(item.values, id_text):
            result.example_rows.append(number)
            continue
        for key, message in problems:
            result.error(number, key, message)
            item.unreadable.add(key)
        result.rows.append(item)
        if len(result.rows) > MAX_ROWS:
            raise ExcelFileError(f"File có hơn {MAX_ROWS} dòng sản phẩm. Hãy chia thành nhiều file.", 413)

    if not only:
        for index in sorted(unlabelled):
            result.errors.append({
                "row": header_number, "column": get_column_letter(index + 1),
                "message": "Cột có dữ liệu nhưng không có tiêu đề (có thể do gộp ô). Hãy ghi tiêu đề hoặc xóa cột.",
            })
    used = {index + 1 for index in keys}
    for first, top, last, bottom in re.findall(rb'<(?:\w+:)?mergeCell\s[^>]*?ref="([A-Z]+)(\d+):([A-Z]+)(\d+)"', xml):
        columns = range(column_index_from_string(first.decode()), column_index_from_string(last.decode()) + 1)
        if int(bottom) > header_number and used.intersection(columns):
            result.errors.append({
                "row": max(int(top), header_number), "column": f"{first.decode()}{int(top)}:{last.decode()}{int(bottom)}",
                "message": "Các ô bị gộp nên không rõ dữ liệu thuộc dòng nào. Hãy bỏ gộp ô (Unmerge) rồi điền từng ô.",
            })
    return result


# --- Writing -----------------------------------------------------------------

_HEAD_FONT = Font(bold=True, color="FFFFFF")
_HEAD_FILL = PatternFill("solid", fgColor="262626")
_EXAMPLE_FONT = Font(italic=True, color="7F7F7F")
_TOP = Alignment(vertical="top", wrap_text=True)
_EDITABLE_ROWS = MAX_ROWS + 1


def _text_cell(sheet, value: str):
    """A cell Excel can never run: always stored as text, even when it starts with "="."""
    cell = WriteOnlyCell(sheet, value=value)
    cell.data_type = "s"
    cell.number_format = "@"
    if value[:1] in {"=", "+", "-", "@", "\t"}:
        cell.quotePrefix = True  # Excel's own leading apostrophe, so editing keeps it as text
    return cell


def _cell(sheet, value):
    if value is None or value == "":
        return None
    if isinstance(value, bool):
        value = "Có" if value else "Không"
    if isinstance(value, str):
        # An over-long text cannot be shown in Excel; blank means "unchanged" on import.
        return _text_cell(sheet, value) if len(value) <= EXCEL_MAX_TEXT else None
    return value


def _heading_row(sheet, headings):
    cells = []
    for heading in headings:
        cell = WriteOnlyCell(sheet, value=heading)
        cell.font, cell.fill, cell.alignment = _HEAD_FONT, _HEAD_FILL, _TOP
        cells.append(cell)
    return cells


def write_workbook(rows: list[dict], categories, sub_categories, rooms, example: bool = False) -> bytes:
    """Build the product sheet and its guide. `rows` map column keys to plain values.

    `categories` and `rooms` are (label, slug); `sub_categories` are (label, slug, category label).
    """
    book = Workbook(write_only=True)
    sheet = book.create_sheet(SHEET_NAME)
    sheet.freeze_panes = "D2"
    for index, column in enumerate(COLUMNS, start=1):
        dimension = sheet.column_dimensions[get_column_letter(index)]
        dimension.width = column.width
        if column.kind == "text":
            dimension.number_format = "@"  # keeps leading zeros the owner types later
    letters = {column.key: get_column_letter(index) for index, column in enumerate(COLUMNS, start=1)}
    last = max(_EDITABLE_ROWS, len(rows) + 1)
    flags = DataValidation(type="list", formula1='"Có,Không"', allow_blank=True, showErrorMessage=False)
    for column in COLUMNS:
        if column.kind == "flag":
            flags.add(f"{letters[column.key]}2:{letters[column.key]}{last}")
    sheet.data_validations.append(flags)

    sheet.append(_heading_row(sheet, [column.heading for column in COLUMNS]))
    if example:
        label, slug = categories[0] if categories else ("", "")
        sample = {
            "id": EXAMPLE_ID, "sku": EXAMPLE_SKU, "name_vi": EXAMPLE_NAME, "name_en": "Milano sofa",
            "price": 1500, "original_price": 1800, "category": label,
            "sub_category": next((item[0] for item in sub_categories if item[2] == label), None),
            "rooms": "; ".join(item[0] for item in rooms[:2]), "in_stock": True, "price_on_request": False,
            "is_new": True, "is_featured": False, "is_best_seller": False, "is_hidden": False,
            "images": "/media/products/anh-1.jpg\n/media/products/anh-2.jpg",
            "description_vi": "Dòng này chỉ là ví dụ, website luôn bỏ qua. Hãy nhập sản phẩm từ dòng 3.",
            "material_vi": "Da bò, khung gỗ sồi", "color_vi": "Nâu", "dimensions_text_vi": "220 x 95 x 85 cm",
            "warranty_vi": "5 năm", "rating": 5,
        }
        cells = []
        for column in COLUMNS:
            cell = _cell(sheet, sample.get(column.key))
            if cell is not None:
                cell = cell if isinstance(cell, Cell) else WriteOnlyCell(sheet, value=cell)
                cell.font = _EXAMPLE_FONT
            cells.append(cell)
        sheet.append(cells)
    for row in rows:
        sheet.append([_cell(sheet, row.get(column.key)) for column in COLUMNS])

    guide = book.create_sheet(GUIDE_NAME)
    for letter, width in zip("ABC", (34, 34, 90)):
        guide.column_dimensions[letter].width = width

    def line(*values):
        cells = [_text_cell(guide, value) if value else None for value in values]
        for cell in cells:
            if cell is not None:
                cell.alignment = _TOP
        guide.append(cells)

    guide.append(_heading_row(guide, ["Cách dùng", "", ""]))
    for title, text in (
        ("Thêm sản phẩm", "Mỗi dòng một sản phẩm, để trống ô ID. Bắt buộc có Tên sản phẩm (tiếng Việt) và Giá bán. Nên có SKU để lần sau nhập lại không bị thêm trùng."),
        ("Sửa sản phẩm", "Bấm “Xuất Excel”, sửa ô cần sửa rồi “Nhập Excel”. Website tìm sản phẩm theo ID, nếu không có ID thì theo SKU. ID và SKU không khớp nhau là lỗi."),
        ("Ô để trống", "Khi sửa: ô trống hoặc cột đã xóa thì giữ nguyên giá trị hiện tại."),
        ("Xóa giá trị một ô", f"Ghi {CLEAR_TEXT} vào ô để xóa giá trị đang có (không dùng cho tên tiếng Việt, giá bán, slug, đánh giá và các cột Có/Không)."),
        ("Xóa sản phẩm", "Dùng nút “Xóa bằng Excel” với file có cột ID hoặc SKU; sản phẩm được chuyển vào Thùng rác và có thể khôi phục. Nhập Excel không bao giờ xóa sản phẩm, kể cả khi sản phẩm không có trong file."),
        ("Thùng rác", "Sản phẩm trong Thùng rác không có trong file xuất và vẫn giữ SKU, slug của mình. Muốn sửa hoặc dùng lại SKU đó thì khôi phục sản phẩm trước."),
        ("Giá từng tùy chọn", "File này KHÔNG chứa và KHÔNG thay đổi giá từng tùy chọn (kích cỡ, phiên bản…). Hãy sửa trong form từng sản phẩm."),
        ("Giới hạn", f"Tối đa {MAX_ROWS} dòng và 1,8 MB mỗi file .xlsx. File xuất quá lớn thì xóa bớt dòng hoặc cột không cần sửa trước khi nhập."),
        ("Dòng ví dụ", "Dòng ví dụ của file mẫu luôn bị bỏ qua. Hãy nhập từ dòng 3, đừng ghi đè lên dòng ví dụ."),
        ("Công thức", "Website dùng kết quả Excel đã tính sẵn trong ô có công thức."),
    ):
        line(title, None, text)
    guide.append([])
    guide.append(_heading_row(guide, ["Danh mục (tên)", "Mã", ""]))
    for label, slug in categories:
        line(label, slug)
    guide.append([])
    guide.append(_heading_row(guide, ["Danh mục con (tên)", "Mã", "Thuộc danh mục"]))
    for label, slug, parent in sub_categories:
        line(label, slug, parent)
    guide.append([])
    guide.append(_heading_row(guide, ["Phòng (tên)", "Mã", ""]))
    for label, slug in rooms:
        line(label, slug)
    guide.append([])
    guide.append(_heading_row(guide, ["Cột", "", "Ý nghĩa"]))
    for column in COLUMNS:
        line(column.heading, None, column.help)

    output = io.BytesIO()
    book.save(output)
    return output.getvalue()
