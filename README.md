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

## Kiểm thử

Backend:

```bash
cd backend
pytest
pip-audit -r requirements.txt
```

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
- `/api/products/admin` và `POST`/`PATCH`/`DELETE` trên `/api/products`: thao tác quản trị, yêu cầu API key nội bộ.

Swagger chỉ bật khi backend chạy ở chế độ debug/development.
