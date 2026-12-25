# Furniture Catalog

Web catalog nội thất dùng FastAPI, SQLAlchemy async, PostgreSQL 18 và Next.js App Router.

## Chạy bằng Docker Compose

Yêu cầu Docker Engine và Docker Compose plugin.

```bash
cp .env.example .env
```

Thay toàn bộ giá trị `generate-a-different-secret-*` trong `.env` bằng các chuỗi ngẫu nhiên độc lập. Sau đó:

```bash
docker compose up -d db
docker compose --profile tools run --rm migrate
# Database mới: tạo sẵn danh mục và phòng (không thêm sản phẩm mẫu)
docker compose --profile tools run --rm migrate python -m app.seed --reference-only
docker compose up --build
```

Chỉ máy local truy cập được frontend tại `http://127.0.0.1:3000` và backend tại `http://127.0.0.1:8000`. Không dùng compose local để triển khai server; xem [README_DEPLOYMENT.md](README_DEPLOYMENT.md).

## Chạy backend thủ công

Yêu cầu Python 3.12+ và PostgreSQL. Từ thư mục `backend`:

```bash
python -m venv .venv
pip install -r requirements-dev.txt
cp .env.example .env
alembic upgrade head
uvicorn app.main:app --reload
```

Trên Windows PowerShell, kích hoạt venv bằng `.venv\Scripts\Activate.ps1` và dùng `Copy-Item .env.example .env`.

## Chạy frontend thủ công

Yêu cầu Node.js 20+. Từ thư mục `frontend`:

```bash
npm ci
cp .env.local.example .env.local
npm run dev
```

Tiếng Anh là ngôn ngữ mặc định: địa chỉ không có mã ngôn ngữ (như `/`) mở `/en`, trừ khi khách đã chọn ngôn ngữ khác bằng nút chuyển ngôn ngữ. Không dùng ngôn ngữ của trình duyệt. Cấu hình ở `frontend/i18n/routing.ts`.

Trang quản trị ở `/{locale}/admin/products` (ví dụ `/vi/admin/products`; `/admin/products` tự thêm mã ngôn ngữ) và được bảo vệ bằng Basic Auth; tab **Lượt bấm liên hệ** nằm ngay trên trang đó. Các Server Actions cũng tự kiểm tra quyền; `ADMIN_PASSWORD` và `ADMIN_API_KEY` phải là hai secret khác nhau.

### Thêm, sửa, xóa nhiều sản phẩm bằng Excel

Trong trang quản trị sản phẩm:

- **Tải file mẫu** để thêm sản phẩm mới, hoặc **Xuất Excel** để lấy toàn bộ sản phẩm ra sửa. Trang tính “Hướng dẫn” trong file liệt kê danh mục, phòng và ý nghĩa từng cột.
- **Nhập Excel**: tìm sản phẩm theo ID, nếu không có ID thì theo SKU; không tìm thấy SKU thì thêm mới. Ô trống hoặc cột đã bỏ giữ nguyên giá trị cũ; ghi `[trống]` để xóa giá trị của một ô. Không bao giờ xóa sản phẩm vắng mặt trong file.
- **Xóa bằng Excel**: chỉ xóa sản phẩm có ID hoặc SKU trong file, phải gõ lại số lượng để xác nhận. Nên bấm xuất các sản phẩm sắp xóa trước.
- Cả hai luôn cho xem trước. Khi ghi, website kiểm tra lại: ghi được tất cả hoặc không ghi gì; dữ liệu đã đổi từ lúc xem trước thì phải xem trước lại.
- Giới hạn mỗi file: `.xlsx`, 1.500 dòng, 1,8 MB (Caddy chặn body trên 2 MB). Website có nhiều hơn thì xóa bớt dòng hoặc cột không sửa trước khi nhập.
- File không chứa giá từng tùy chọn; sửa giá tùy chọn và đổi SKU đang có trong form từng sản phẩm.

### Tải ảnh từ máy tính

- **Trong form sản phẩm**: chọn hoặc kéo thả nhiều ảnh, đổi thứ tự, chọn ảnh chính, bỏ ảnh, hoặc dán URL như trước. Sản phẩm chỉ thay đổi khi bấm **Lưu sản phẩm**.
- **Tab “Tải ảnh hàng loạt”**: chọn tối đa 500 ảnh đặt tên theo SKU: `SKU.jpg`, `SKU-1.jpg`, `SKU_2.png`. Ảnh không có số đứng trước, rồi tới số nhỏ (số có 1–3 chữ số). Website cho xem trước rồi mới tải.
  - Tên file trùng nguyên một SKU thì luôn thuộc SKU đó: có cả SKU `SF` và `SF-1` thì `SF-1.jpg` là ảnh của `SF-1`, và bản xem trước có ghi chú. Tên có thể thuộc nhiều SKU, hoặc hai file cùng một vị trí, bị báo lỗi chứ không đoán.
  - “Thêm vào ảnh đang có” giữ ảnh chính cũ. “Thay ảnh đang có” chỉ thay khi mọi ảnh của sản phẩm đó đã tải xong.
  - Ảnh lỗi không ảnh hưởng ảnh đã lưu; bấm **Thử lại** để làm tiếp phần còn thiếu.
- Nhận JPG, PNG, WebP. Trình duyệt thu nhỏ cạnh dài còn 2.000 px và xoay đúng chiều; server kiểm tra lại, mã hóa lại và bỏ vị trí GPS, thông tin máy ảnh. Mỗi sản phẩm tối đa 50 ảnh.
- **HEIC của iPhone không được nhận**: đổi sang JPG, hoặc đặt iPhone ở Cài đặt → Camera → Định dạng → Tương thích nhất trước khi chụp.
- Bỏ hoặc thay ảnh không xóa file đã lưu trong kho ảnh.
- Nơi lưu: Cloudflare R2 nếu có cấu hình `R2_*`, nếu không thì thư mục `PRODUCT_MEDIA_DIR`. `docker-compose.yml` luôn dùng `./media/cleaned`; trên Linux, thư mục này phải cho user trong container ghi. Khi dùng thư mục local, `MEDIA_PUBLIC_BASE_URL` phải trỏ về chính backend.

## Kiểm thử

Backend:

```bash
cd backend
pytest
pip-audit -r requirements.txt --ignore-vuln CVE-2026-137940
```

`CVE-2026-137940` (Pillow, phép chia trong `ImageMath`) có ở mọi bản Pillow tới 13.0.0 và chưa có bản vá trên PyPI. Website không dùng `ImageMath` và chỉ mở JPEG, PNG, WebP nên không bị ảnh hưởng. Khi có bản Pillow mới hơn 13.0.0, hãy nâng cấp rồi bỏ `--ignore-vuln`.

Frontend (`npm test` cần Node.js 22.18+):

```bash
cd frontend
npm test
npm run lint
npm run build
npm audit --omit=dev
```

## Cấu trúc chính

- `backend/app`: API, schema, service và cấu hình.
- `backend/alembic`: database migrations.
- `backend/requirements.txt`: dependency runtime production.
- `backend/requirements-dev.txt`: dependency kiểm thử/phát triển.
- `frontend`: ứng dụng Next.js.
- `ops/postgres/init`: khởi tạo role DB ít quyền.
- `docker-compose.prod.yml`, `Caddyfile`: production stack và reverse proxy HTTPS.

## Endpoint

- `/health`: liveness, không truy vấn DB.
- `/api/products`: danh sách, lọc, tìm kiếm và phân trang.
- `/api/products/{id}`: chi tiết sản phẩm.
- `POST /api/contact-clicks`: cộng một lượt bấm nút liên hệ vào tổng theo ngày; không lưu thông tin khách.
- `/api/contact-clicks/admin`: xếp hạng sản phẩm theo lượt bấm, yêu cầu API key nội bộ.
- `/api/products/admin/excel/*`: file mẫu, xuất, xem trước, nhập và xóa bằng Excel, yêu cầu API key nội bộ.
- `/api/products/admin/photos`, `/match`, `/attach`: tải ảnh, ghép ảnh theo SKU và gắn vào sản phẩm, yêu cầu API key nội bộ.
- `/api/products/admin` và `POST`/`PATCH`/`DELETE` trên `/api/products`: thao tác quản trị, yêu cầu API key nội bộ.

Swagger chỉ bật khi backend chạy ở chế độ debug/development.
