# Prompt: Xây dựng Web Catalog Nội Thất

## FastAPI + PostgreSQL + Next.js

## 1. Vai trò

Bạn là một Fullstack Developer giàu kinh nghiệm, thành thạo:

* Python 3.12
* FastAPI
* SQLAlchemy 2.x
* PostgreSQL
* Alembic
* Pydantic v2
* React
* Next.js App Router
* TypeScript
* Tailwind CSS

Bạn có trách nhiệm xây dựng một project hoàn chỉnh, có cấu trúc rõ ràng, dễ bảo trì, dễ mở rộng và có thể chạy được trong môi trường development.

---

# 2. Mục tiêu hệ thống

Xây dựng một website catalog sản phẩm nội thất phục vụ:

* Tra cứu sản phẩm
* Tìm kiếm sản phẩm
* Lọc sản phẩm
* Phân trang
* Xem chi tiết sản phẩm
* Điều hướng theo phòng và danh mục

Hệ thống gồm:

* Backend FastAPI cung cấp REST API
* PostgreSQL lưu trữ dữ liệu
* Frontend Next.js hiển thị giao diện
* Dữ liệu seed để kiểm thử

Đây là phiên bản catalog thuần túy, không phải website thương mại điện tử đầy đủ.

## Tuyệt đối không triển khai

* Giỏ hàng
* Thanh toán
* Đăng nhập
* Đăng ký
* Phân quyền
* Admin panel
* Quản lý đơn hàng
* Checkout
* Wishlist
* Review sản phẩm

Không tự ý thêm các chức năng ngoài phạm vi trên.

---

# 3. Yêu cầu công nghệ

## Backend

Sử dụng thống nhất:

* Python 3.12
* FastAPI
* SQLAlchemy 2.x
* SQLAlchemy AsyncSession
* asyncpg
* PostgreSQL
* Pydantic v2
* Alembic
* python-dotenv hoặc pydantic-settings
* Uvicorn

Toàn bộ database layer phải sử dụng async thống nhất.

Không được trộn:

* psycopg2 với asyncpg
* Session đồng bộ với AsyncSession
* Engine đồng bộ với async route

## Frontend

Sử dụng:

* Next.js App Router
* TypeScript
* Tailwind CSS
* React Server Components khi phù hợp
* Client Components cho phần tương tác
* Native `fetch`
* `next/image`
* TypeScript strict mode

Không sử dụng `any` nếu không thực sự cần thiết.

---

# 4. Cấu trúc thư mục tổng thể

```text
furniture-catalog/
  backend/
  frontend/
  docker-compose.yml
  README.md
```

---

# 5. Backend

## 5.1. Cấu trúc thư mục

```text
backend/
  app/
    __init__.py
    main.py

    core/
      __init__.py
      config.py
      database.py

    models/
      __init__.py
      product.py

    schemas/
      __init__.py
      product.py

    services/
      __init__.py
      product_service.py

    routers/
      __init__.py
      products.py

    seed.py

  alembic/
    versions/
    env.py

  alembic.ini
  requirements.txt
  .env.example
```

**Nguyên tắc phân tầng:** `routers/` chỉ nhận request, validate qua `schemas/`, gọi hàm tương ứng trong `services/product_service.py`, rồi trả response. Toàn bộ logic tính offset/limit/total_pages, logic build query filter (category, room ARRAY, sub_category, search, sort, featured, best_seller, in_stock) đặt trong `services/product_service.py` — không đặt trực tiếp trong router hay `main.py`.

---

## 5.2. Biến môi trường

Không hardcode thông tin database.

Tạo file:

```text
backend/.env.example
```

Nội dung gợi ý:

```env
APP_NAME=Furniture Catalog API
APP_ENV=development
DEBUG=true

DATABASE_HOST=localhost
DATABASE_PORT=5432
DATABASE_USER=postgres
DATABASE_PASSWORD=postgres
DATABASE_NAME=furniture_catalog

BACKEND_CORS_ORIGINS=http://localhost:3000
```

Tạo `app/core/config.py` để đọc biến môi trường.

Phải hỗ trợ nhiều frontend origin trong `BACKEND_CORS_ORIGINS`, phân tách bằng dấu phẩy.

Không sử dụng:

```python
allow_origins=["*"]
```

khi bật:

```python
allow_credentials=True
```

---

## 5.3. Kết nối database

Tạo `app/core/database.py`.

Sử dụng:

* `create_async_engine`
* `async_sessionmaker`
* `AsyncSession`
* dependency `get_db`

Database URL có dạng:

```text
postgresql+asyncpg://user:password@host:port/dbname
```

Không hardcode URL database.

---

# 6. Product Model

Tạo SQLAlchemy model `Product`.

## Fields bắt buộc

| Field             | Kiểu database         | Ghi chú                       |
| ----------------- | --------------------- | ------------------------------ |
| id                | Integer               | Primary key, auto increment   |
| name              | String(255)           | Tên sản phẩm                  |
| price             | Numeric(15, 0)        | Giá VNĐ, không dùng Float     |
| category          | String(100)           | Sofa, Giường, Tủ, Bàn, Ghế... |
| room              | ARRAY(String)         | Có thể chứa nhiều phòng       |
| sub_category      | String(100), nullable | Ví dụ accessories, lighting, decoration |
| short_description | String(500)           | Hiển thị trên product card    |
| long_description  | Text                  | Nội dung chi tiết             |
| specs             | JSONB                 | Thông số kỹ thuật             |
| image_url         | String(1000)          | URL ảnh                       |
| is_featured       | Boolean               | Mặc định false                |
| is_best_seller    | Boolean               | Mặc định false                |
| in_stock          | Boolean               | Mặc định true                 |
| created_at        | DateTime timezone     | Thời điểm tạo                 |
| updated_at        | DateTime timezone     | Thời điểm cập nhật            |

## Quy định cụ thể

### Category vs Sub-category

`category` là loại sản phẩm chính (Sofa, Giường, Tủ, Bàn, Ghế, Kệ, Đèn...). `sub_category` là phân loại phụ, độc lập với category, dùng riêng cho nhóm "Phụ kiện & trang trí" (`accessories`, `lighting`, `decoration`). Hai field này **không trộn lẫn** — một sản phẩm đèn trang trí có thể có `category="Đèn"` và `sub_category="lighting"` cùng lúc; menu "Phụ kiện & trang trí" ở Navbar lọc theo `sub_category`, còn Category Section ở trang chủ chỉ hiển thị các `category` chính, không liệt kê "Phụ kiện" trong đó (tránh trùng lặp với mục Navbar).

### Price

Dùng:

```python
Numeric(15, 0)
```

Không dùng:

```python
Float
```

Trong Python sử dụng:

```python
Decimal
```

### Room

Dùng PostgreSQL ARRAY:

```python
from sqlalchemy.dialects.postgresql import ARRAY
```

Ví dụ:

```python
room = ["living-room", "office"]
```

Một sản phẩm có thể thuộc nhiều không gian cùng lúc.

### Specs

Dùng PostgreSQL JSONB.

Ví dụ:

```json
{
  "dimensions": "220 x 90 x 80 cm",
  "material": "Gỗ sồi và vải polyester",
  "color": "Be",
  "warranty": "12 tháng"
}
```

Không dùng Text để lưu JSON.

---

# 7. Database Index

Tạo index cho các field thường xuyên lọc:

* `name`
* `category`
* `sub_category`
* `price`
* `created_at`

Tạo GIN index cho field:

```text
room
```

để hỗ trợ truy vấn PostgreSQL ARRAY hiệu quả.

Có thể tạo index trong Alembic migration.

---

# 8. Pydantic Schemas

Tạo file:

```text
app/schemas/product.py
```

Sử dụng Pydantic v2.

Dùng:

```python
ConfigDict(from_attributes=True)
```

Tạo tối thiểu các schema:

```text
ProductResponse
ProductListResponse
```

## ProductResponse

Bao gồm toàn bộ field cần thiết cho frontend.

Field `room` phải có type:

```python
list[str]
```

Field `price` có thể giữ dưới dạng `Decimal`.

## ProductListResponse

Response bắt buộc có cấu trúc:

```json
{
  "items": [],
  "page": 1,
  "limit": 12,
  "total_items": 100,
  "total_pages": 9
}
```

Không trả về danh sách thuần túy.

---

# 9. Service Layer

Tạo file:

```text
app/services/product_service.py
```

Chứa các hàm business logic thuần túy (nhận `AsyncSession` + tham số filter, trả về dữ liệu — không phụ thuộc trực tiếp vào FastAPI request/response):

```text
get_products(db, page, limit, category, room, sub_category, search, sort, featured, best_seller, in_stock) -> ProductListResponse-like data
get_product_by_id(db, id) -> Product | None
```

Toàn bộ logic ở mục 10 (thứ tự xử lý filter/search/sort) và logic phân trang ở mục 9.2 đặt tại đây. `routers/products.py` chỉ gọi các hàm này và xử lý HTTP (404, validation error).

---

# 10. API Endpoints

Base prefix:

```text
/api
```

---

## 10.1. Health Check

```http
GET /health
```

Response:

```json
{
  "status": "ok"
}
```

---

## 10.2. Danh sách sản phẩm

```http
GET /api/products
```

## Query parameters

| Param        | Type   | Mặc định | Ghi chú                   |
| ------------ | ------ | -------- | -------------------------- |
| page         | int    | 1        | Tối thiểu 1               |
| limit        | int    | 12       | Từ 1 đến 100              |
| category     | string | null     | Lọc category              |
| room         | string | null     | Lọc theo room trong ARRAY |
| sub_category | string | null     | Ví dụ accessories         |
| search       | string | null     | Tìm theo tên              |
| sort         | string | null     | Kiểu sắp xếp              |
| featured     | bool   | null     | Sản phẩm nổi bật          |
| best_seller  | bool   | null     | Sản phẩm bán chạy         |
| in_stock     | bool   | null     | Tình trạng còn hàng       |

## Sort values hợp lệ

```text
price_asc
price_desc
name
newest
```

Nếu giá trị `sort` không hợp lệ, FastAPI phải trả lỗi validation rõ ràng.

## Search

Search theo tên:

* Không phân biệt hoa thường
* Sử dụng `ilike`
* Trim khoảng trắng đầu cuối
* Nếu search rỗng thì bỏ qua filter

Ví dụ:

```python
Product.name.ilike(f"%{search}%")
```

## Filter room ARRAY

Phải lọc sản phẩm có mảng `room` chứa giá trị được truyền vào.

Ví dụ:

```text
room=living-room
```

Trả về sản phẩm có:

```json
["living-room"]
```

hoặc:

```json
["living-room", "office"]
```

Có thể sử dụng:

```python
Product.room.any(room)
```

hoặc:

```python
Product.room.contains([room])
```

Phải có comment trong code (trong `product_service.py`) giải thích logic filter ARRAY.

## Pagination

Phải tính (trong `product_service.py`):

```python
offset = (page - 1) * limit
```

Query dữ liệu bằng:

```python
.offset(offset).limit(limit)
```

Tổng số trang:

```python
total_pages = ceil(total_items / limit)
```

Phải có comment rõ trong code giải thích:

* Vì sao offset được tính như trên
* Ý nghĩa của limit
* Cách lấy total_items
* Cách tính total_pages

---

## 10.3. Chi tiết sản phẩm

```http
GET /api/products/{id}
```

Yêu cầu:

* Trả về toàn bộ thông tin sản phẩm
* Nếu không tìm thấy thì trả HTTP 404
* Message rõ ràng

Ví dụ:

```json
{
  "detail": "Product not found"
}
```

---

# 11. Filter, Search và Sort — Thứ tự xử lý trong Service

Thứ tự xử lý query nên rõ ràng (trong `product_service.py`):

1. Khởi tạo base query
2. Áp dụng category filter
3. Áp dụng room ARRAY filter
4. Áp dụng sub_category filter
5. Áp dụng featured filter
6. Áp dụng best_seller filter
7. Áp dụng in_stock filter
8. Áp dụng search
9. Áp dụng sort
10. Query total count
11. Áp dụng offset và limit
12. Trả response phân trang

Code phải có comment giải thích từng phần.

---

# 12. Alembic Migration

Bắt buộc sử dụng Alembic.

Không coi:

```python
Base.metadata.create_all()
```

là giải pháp migration production.

Yêu cầu:

* Cấu hình Alembic chạy được với SQLAlchemy async
* Tạo migration đầu tiên cho bảng `products`
* Tạo index cần thiết
* Tạo GIN index cho `room`

README phải có lệnh:

```bash
alembic upgrade head
```

---

# 13. Seed Data

Tạo file:

```text
app/seed.py
```

## Yêu cầu dữ liệu

Seed ít nhất:

```text
30 sản phẩm
```

Không chỉ seed 10 sản phẩm vì cần đủ dữ liệu kiểm thử phân trang với `limit=12`.

Các sản phẩm phải có nhiều category khác nhau:

* Sofa
* Giường
* Tủ
* Bàn
* Ghế
* Kệ
* Đèn
* Trang trí

Các room:

* living-room
* dining-room
* bedroom
* office
* outdoor

Các sub-category:

* accessories
* lighting
* decoration

Ít nhất 5 sản phẩm phải có nhiều hơn một room.

Ví dụ:

```json
["living-room", "office"]
```

Mỗi sản phẩm cần có:

* Tên hợp lý
* Giá hợp lý
* Mô tả ngắn
* Mô tả dài thực tế
* Specs đầy đủ
* URL ảnh cố định
* is_featured
* is_best_seller
* in_stock

Không sử dụng URL ảnh ngẫu nhiên thay đổi mỗi lần tải.

Ưu tiên URL cố định từ Unsplash hoặc ảnh local.

## Chống seed trùng

Seed script phải:

* Kiểm tra database trước khi insert
* Không insert lại nếu đã có dữ liệu
* Không tạo dữ liệu trùng khi chạy nhiều lần

Cung cấp lệnh:

```bash
python -m app.seed
```

Có thể tự động seed trong development nếu database rỗng, nhưng phải đảm bảo idempotent.

---

# 14. FastAPI Application

Tạo file:

```text
app/main.py
```

Yêu cầu:

* Khởi tạo FastAPI app
* Cấu hình CORS
* Include products router
* Có health endpoint
* Có logging cơ bản
* Có startup hoặc lifespan handler phù hợp
* Không chứa business logic (chỉ khởi tạo app, include router, middleware)

---

# 15. Backend Requirements

Tạo:

```text
backend/requirements.txt
```

Bao gồm tối thiểu:

```text
fastapi
uvicorn[standard]
sqlalchemy
asyncpg
alembic
pydantic
pydantic-settings
python-dotenv
greenlet
pytest
pytest-asyncio
httpx
```

Có thể cố định version phù hợp để tránh xung đột.

---

# 16. Frontend

## 16.1. Cấu trúc thư mục

```text
frontend/
  app/
    globals.css
    layout.tsx
    page.tsx

    products/
      page.tsx
      ProductsClient.tsx
      loading.tsx
      error.tsx

    product/
      [id]/
        page.tsx
        loading.tsx
        not-found.tsx

  components/
    Navbar.tsx
    HeroSection.tsx
    ProductCard.tsx
    ProductGrid.tsx
    ProductFilters.tsx
    ProductTabs.tsx
    Pagination.tsx
    RoomSection.tsx
    CategorySection.tsx
    EmptyState.tsx
    ErrorState.tsx
    ProductSkeleton.tsx

  lib/
    api.ts
    constants.ts
    format.ts

  types/
    product.ts

  public/

  package.json
  tsconfig.json
  next.config.ts
  postcss.config.js
  .env.local.example
```

---

# 17. Frontend Environment

Tạo:

```text
frontend/.env.local.example
```

Nội dung:

```env
NEXT_PUBLIC_API_URL=http://localhost:8000
```

Không hardcode backend URL trong component.

Mọi API call phải sử dụng:

```text
NEXT_PUBLIC_API_URL
```

---

# 18. TypeScript Types

Tạo:

```text
types/product.ts
```

Ví dụ:

```typescript
export interface ProductSpecs {
  dimensions?: string;
  material?: string;
  color?: string;
  warranty?: string;
  [key: string]: string | number | boolean | undefined;
}

export interface Product {
  id: number;
  name: string;
  price: string;
  category: string;
  room: string[];
  sub_category: string | null;
  short_description: string;
  long_description: string;
  specs: ProductSpecs;
  image_url: string;
  is_featured: boolean;
  is_best_seller: boolean;
  in_stock: boolean;
  created_at: string;
  updated_at: string;
}
```

Lưu ý:

```text
room phải là string[]
```

Không được khai báo:

```typescript
room: string
```

Tạo thêm:

```typescript
export interface ProductListResponse {
  items: Product[];
  page: number;
  limit: number;
  total_items: number;
  total_pages: number;
}
```

---

# 19. API Client

Tạo:

```text
lib/api.ts
```

Bao gồm các hàm:

```typescript
getProducts()
getProductById()
```

Yêu cầu:

* Tạo query string từ filter
* Không truyền param rỗng
* Xử lý HTTP error
* Có type trả về rõ ràng
* Không lặp logic fetch ở nhiều component

Ví dụ filter interface:

```typescript
export interface ProductQueryParams {
  page?: number;
  limit?: number;
  category?: string;
  room?: string;
  sub_category?: string;
  search?: string;
  sort?: "price_asc" | "price_desc" | "name" | "newest";
  featured?: boolean;
  best_seller?: boolean;
  in_stock?: boolean;
}
```

---

# 20. Navbar

Tạo component:

```text
components/Navbar.tsx
```

Navbar hiển thị trên mọi trang.

Menu:

| Label                | Link                                 |
| --------------------- | ------------------------------------- |
| Sản phẩm             | `/products`                          |
| Phòng khách          | `/products?room=living-room`         |
| Phòng Ăn             | `/products?room=dining-room`         |
| Phòng Ngủ            | `/products?room=bedroom`             |
| Không Gian Làm Việc  | `/products?room=office`              |
| Ngoài Trời           | `/products?room=outdoor`             |
| Phụ kiện & trang trí | `/products?sub_category=accessories` |

Yêu cầu:

* Responsive
* Có menu mobile
* Highlight menu phù hợp nếu có thể
* Không thêm icon hoặc hiệu ứng quá rườm rà
* Phong cách tối giản, cao cấp

---

# 21. Trang chủ

Route:

```text
/
```

File:

```text
app/page.tsx
```

Sử dụng Server Component.

Trang chủ gồm:

## Hero Section

* Banner full-width
* Ảnh không gian nội thất
* Tagline ngắn
* CTA dẫn tới `/products`

Ví dụ CTA:

```text
Khám phá bộ sưu tập
```

## Featured Products

Gọi API:

```text
GET /api/products?featured=true&limit=8
```

Hiển thị sản phẩm nổi bật.

## Room Section

Hiển thị các không gian:

* Phòng khách
* Phòng ăn
* Phòng ngủ
* Không gian làm việc
* Ngoài trời

Mỗi item dẫn tới:

```text
/products?room=...
```

## Category Section

Hiển thị **chỉ các category chính** (không bao gồm "Phụ kiện" — mục này đã có sẵn trong Navbar qua `sub_category=accessories`, tránh trùng lặp điều hướng):

* Sofa
* Giường
* Tủ
* Bàn
* Ghế

Mỗi item dẫn tới:

```text
/products?category=...
```

---

# 22. Trang danh sách sản phẩm

Route:

```text
/products
```

Cấu trúc đề xuất:

* `app/products/page.tsx` là Server Component
* Đọc `searchParams`
* Truyền dữ liệu ban đầu hoặc query params vào `ProductsClient.tsx`
* `ProductsClient.tsx` xử lý tương tác filter và URL

Frontend phải hỗ trợ URL như:

```text
/products?room=living-room
/products?sub_category=accessories
/products?category=Sofa
/products?search=sofa&sort=price_asc&page=2
```

## UI bắt buộc

* Thanh tìm kiếm
* Category filter
* Sort dropdown
* Filter room nếu cần
* Product tabs
* Product grid
* Next/Prev pagination
* Tổng số sản phẩm
* Trạng thái loading
* Trạng thái không có dữ liệu
* Trạng thái lỗi

---

# 23. Product Tabs

Tabs gồm:

* Tất cả
* Nổi bật
* Bán chạy
* Mới về

Mapping:

| Tab      | Query              |
| -------- | ------------------- |
| Tất cả   | Không thêm filter  |
| Nổi bật  | `featured=true`    |
| Bán chạy | `best_seller=true` |
| Mới về   | `sort=newest`      |

Không tạo tab chỉ để trang trí.

Khi đổi tab phải cập nhật query string.

---

# 24. Đồng bộ Filter với URL

Khi người dùng:

* Tìm kiếm
* Chọn category
* Chọn sort
* Đổi tab
* Chuyển trang

Phải cập nhật query string URL.

Ví dụ:

```text
/products?room=living-room&category=Sofa&sort=price_asc&page=2
```

Khi refresh trang:

* Filter vẫn được giữ
* Trang vẫn hiển thị đúng dữ liệu
* Link có thể chia sẻ

Khi thay đổi filter chính, reset page về 1.

Ví dụ:

* Đang page=3
* Người dùng đổi category
* URL phải trở về page=1

---

# 25. Product Card

Component:

```text
components/ProductCard.tsx
```

Hiển thị:

* Ảnh lớn
* Badge "Còn hàng" hoặc "Hết hàng"
* Badge "Nổi bật" hoặc "Bán chạy" nếu có
* Tên sản phẩm
* Category
* Giá VNĐ
* Mô tả ngắn
* Link xem chi tiết

Sử dụng `next/image`.

Giá format theo locale Việt Nam:

```typescript
new Intl.NumberFormat("vi-VN", {
  style: "currency",
  currency: "VND",
}).format(...)
```

---

# 26. Pagination

Component:

```text
components/Pagination.tsx
```

Yêu cầu:

* Nút Previous
* Nút Next
* Hiển thị page hiện tại
* Disable Previous ở page 1
* Disable Next ở page cuối
* Giữ lại toàn bộ query params hiện tại
* Chỉ thay đổi `page`

Không reload mất filter.

---

# 27. Loading State

Phải có loading state rõ ràng.

Có thể sử dụng:

* Skeleton cards
* `loading.tsx`
* Spinner nhẹ

Không để giao diện trắng.

---

# 28. Empty State

Khi không có sản phẩm:

* Hiển thị thông báo rõ
* Có nút reset filter
* Không crash
* Không hiển thị grid rỗng mà không giải thích

Ví dụ:

```text
Không tìm thấy sản phẩm phù hợp với bộ lọc hiện tại.
```

---

# 29. Error State

Khi backend lỗi:

* Hiển thị thông báo rõ
* Có nút thử lại nếu phù hợp
* Không render màn hình trắng
* Không hiển thị stack trace cho người dùng

---

# 30. Trang chi tiết sản phẩm

Route:

```text
/product/[id]
```

File:

```text
app/product/[id]/page.tsx
```

Sử dụng Server Component.

Lý do:

* Tốt cho SEO
* Fetch dữ liệu trước khi render
* Dễ sử dụng `notFound()`
* Giảm JavaScript phía client

Hiển thị:

* Ảnh lớn
* Tên sản phẩm
* Giá
* Category
* Danh sách room
* Sub-category nếu có
* Tình trạng hàng
* Specs
* Long description
* Nút quay lại danh sách

Nếu sản phẩm không tồn tại:

```typescript
notFound()
```

Tạo:

```text
app/product/[id]/not-found.tsx
```

Không crash khi ID không tồn tại.

---

# 31. Next.js Image Configuration

Tạo:

```text
next.config.ts
```

Khai báo `remotePatterns` cho domain ảnh đang dùng.

Ví dụ:

```typescript
images: {
  remotePatterns: [
    {
      protocol: "https",
      hostname: "images.unsplash.com",
    },
  ],
}
```

Không sử dụng ảnh remote mà không cấu hình.

Không sử dụng URL Unsplash động thay đổi ngẫu nhiên mỗi lần tải.

---

# 32. Giao diện UI/UX

Phong cách lấy cảm hứng từ website nội thất cao cấp, tối giản.

## Tone màu

* Nền trắng
* Xám nhạt
* Đen hoặc xám đậm cho chữ
* Một màu accent nhẹ
* Không dùng màu quá rực

## Typography

* Font hiện đại
* Chữ không quá đậm
* Nhiều khoảng trắng
* Tiêu đề rõ
* Không nhồi nhiều nội dung

## Hero

* Ảnh lớn full-width
* Tagline ngắn
* CTA rõ
* Overlay nhẹ để chữ dễ đọc

## Product Grid

Responsive:

```text
Mobile: 1 cột
Tablet: 2 cột
Desktop: 3 hoặc 4 cột
```

## Responsive

Giao diện phải hoạt động tốt trên:

* Mobile
* Tablet
* Desktop

---

# 33. Docker Compose

Tạo file:

```text
docker-compose.yml
```

Bao gồm tối thiểu:

* PostgreSQL
* Backend
* Frontend

Có volume cho PostgreSQL.

Có healthcheck cho database.

Ví dụ service:

```text
db
backend
frontend
```

Backend chỉ khởi động sau khi database healthy.

Frontend gọi backend qua biến môi trường phù hợp.

Nếu Docker networking và browser URL khác nhau, phải cấu hình đúng:

* Server-side fetch có thể dùng hostname nội bộ Docker
* Client-side fetch phải dùng URL browser truy cập được

Không cấu hình API URL sai khiến frontend chỉ chạy được trong Docker nhưng browser không gọi được.

---

# 34. README

Tạo README ở root.

README phải có:

## Yêu cầu hệ thống

* Python 3.12
* Node.js 20+
* PostgreSQL 15+
* Docker và Docker Compose nếu chạy container

## Cách chạy thủ công

### Tạo database

Ví dụ:

```sql
CREATE DATABASE furniture_catalog;
```

### Backend

```bash
cd backend
python -m venv .venv
```

Windows:

```bash
.venv\Scripts\activate
```

Linux/macOS:

```bash
source .venv/bin/activate
```

Cài package:

```bash
pip install -r requirements.txt
```

Copy env:

```bash
cp .env.example .env
```

Chạy migration:

```bash
alembic upgrade head
```

Seed data:

```bash
python -m app.seed
```

Chạy backend:

```bash
uvicorn app.main:app --reload
```

Backend URL:

```text
http://localhost:8000
```

Swagger:

```text
http://localhost:8000/docs
```

### Frontend

```bash
cd frontend
npm install
```

Copy env:

```bash
cp .env.local.example .env.local
```

Chạy:

```bash
npm run dev
```

Frontend URL:

```text
http://localhost:3000
```

## Cách chạy Docker

```bash
docker compose up --build
```

---

# 35. Testing

## Backend tests

Viết test tối thiểu cho:

1. `GET /health`
2. `GET /api/products`
3. Phân trang
4. Filter category
5. Filter room ARRAY
6. Search theo tên
7. Sort price ascending
8. Sort price descending
9. Filter featured
10. `GET /api/products/{id}`
11. ID không tồn tại trả 404

Sử dụng:

* pytest
* pytest-asyncio
* httpx

Test không được phụ thuộc trực tiếp vào database production.

Có thể dùng database test riêng.

---

# 36. Kiểm tra chất lượng trước khi hoàn thành

Trước khi kết thúc phải chạy tối thiểu:

## Backend

```bash
pytest
```

Nếu có lint:

```bash
ruff check .
```

## Frontend

```bash
npm run lint
npm run build
```

Phải sửa các lỗi:

* Import lỗi
* TypeScript lỗi
* Build lỗi
* API URL lỗi
* Next Image domain lỗi
* SQLAlchemy async lỗi
* Pydantic serialization lỗi
* Decimal format lỗi

Không kết luận hoàn thành nếu project chưa build được.

---

# 37. Yêu cầu về cách thực hiện

Nếu đang làm việc trong coding agent hoặc workspace có quyền tạo file:

* Không in toàn bộ code trong chat
* Trực tiếp tạo các file trong workspace
* Không bỏ sót file cấu hình
* Chạy migration
* Chạy seed
* Chạy test
* Chạy frontend build
* Sửa lỗi nếu có
* Sau khi hoàn tất, báo cáo ngắn các file đã tạo và cách chạy

Nếu không có quyền tạo file:

* Xuất code theo từng file
* Ghi rõ đường dẫn file trước mỗi code block
* Không bỏ qua nội dung bằng dấu `...`
* Không ghi pseudo-code
* Không để TODO chưa triển khai
* Không chỉ đưa skeleton

---

# 38. Quy tắc code

* Code phải chạy được
* Không dùng pseudo-code
* Không dùng placeholder kiểu `implement later`
* Không hardcode secret
* Không hardcode database URL
* Không hardcode API URL
* Không lặp code fetch
* Không đặt business logic trong component UI hoặc trong router — đặt trong `services/`
* Không dùng Float cho giá
* Không dùng Text cho specs
* Không khai báo room là string
* Không thêm chức năng ngoài phạm vi catalog
* Có comment rõ ở logic phân trang
* Có comment rõ ở logic filter ARRAY
* Có xử lý loading, empty, error và 404

---

# 39. Kết quả đầu ra bắt buộc

Sau khi hoàn thành, project phải có đầy đủ:

## Backend

* FastAPI app
* Async SQLAlchemy
* PostgreSQL
* Product model
* Pydantic schemas
* Service layer (`product_service.py`)
* Product router
* Pagination
* Search
* Filter
* Sort
* Room ARRAY filter
* Alembic migration
* Seed 30+ sản phẩm
* Health endpoint
* CORS
* Tests
* `.env.example`
* `requirements.txt`

## Frontend

* Next.js App Router
* TypeScript
* Tailwind CSS
* Navbar
* Hero
* Featured products
* Room sections
* Category sections
* Product listing
* Product filters
* Product tabs
* Search
* Sort
* Pagination
* Product details
* Loading state
* Empty state
* Error state
* 404 state
* Responsive UI
* `.env.local.example`
* `next.config.ts`
* `package.json`

## Chung

* Docker Compose
* README
* Hướng dẫn chạy
* Project build thành công
* Backend tests chạy thành công

---

# 40. Cách đưa prompt này vào Coding Agent

Prompt này (~40 mục) phù hợp nhất với **coding agent có quyền tạo file và chạy lệnh** (Claude Code, Cursor Agent, Cline...), không phù hợp để dán nguyên vào chat thường rồi chờ nhận code — vì lượng file quá lớn để sinh trong 1 lần trả lời (dễ bị cắt, dễ thiếu sót, khó review).

**Với coding agent, khuyến nghị chia thành các milestone để agent tự triển khai tuần tự và bạn review được từng bước, thay vì chạy hết 40 mục trong 1 lệnh:**

1. **Milestone 1 — Backend nền tảng:** mục 4–8 (cấu trúc thư mục, config, database, model, schema)
2. **Milestone 2 — Service + API:** mục 9–11 (service layer, endpoints, filter/search/sort)
3. **Milestone 3 — Migration + Seed:** mục 12–13 (Alembic, seed 30 sản phẩm)
4. **Milestone 4 — Backend hoàn thiện:** mục 14–15, 35–36 (main.py, requirements, tests, chạy thử)
5. **Milestone 5 — Frontend nền tảng:** mục 16–20 (cấu trúc, types, api client, Navbar)
6. **Milestone 6 — Trang chủ + trang danh sách:** mục 21–24
7. **Milestone 7 — Component UI + trang chi tiết:** mục 25–30
8. **Milestone 8 — Polish + Docker + README:** mục 31–34, 36

Cách làm cụ thể: dán toàn bộ prompt vào agent 1 lần làm ngữ cảnh chung, sau đó yêu cầu riêng "Bắt đầu với Milestone 1, dừng lại để tôi review trước khi qua Milestone 2". Agent vẫn có toàn bộ 40 mục để tham chiếu xuyên suốt, nhưng bạn kiểm soát được tiến độ và bắt lỗi sớm thay vì nhận 1 project khổng lồ khó review cùng lúc.

Nếu dùng chat thường (không phải agent), nên tách hẳn thành 8 lượt hỏi riêng theo milestone trên, mỗi lượt kèm lại phần model/schema liên quan để AI không mất ngữ cảnh.
