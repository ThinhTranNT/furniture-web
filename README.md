# Furniture Catalog (Web Catalog Nội Thất)

Hệ thống Web Catalog Sản phẩm Nội thất sang trọng được xây dựng với **FastAPI (Python 3.12 + Async SQLAlchemy 2.x + PostgreSQL)** và **Next.js App Router (TypeScript + Tailwind CSS)**.

Đây là phiên bản **Pure Catalog** phục vụ việc tra cứu, lọc, tìm kiếm, phân trang và xem chi tiết sản phẩm nội thất theo từng không gian sống.

---

## 🛠 Công Nghệ Sử Dụng

### Backend
- **Python 3.12**
- **FastAPI** (REST API)
- **Async SQLAlchemy 2.x** (`AsyncSession`, `create_async_engine`)
- **asyncpg** (PostgreSQL Async Driver)
- **PostgreSQL 15** (Lưu trữ dữ liệu, mảng `ARRAY(String)` và `JSONB` với GIN Index)
- **Alembic** (Database Migration Async)
- **Pydantic v2** (`pydantic-settings`, `ConfigDict`)
- **Pytest + Pytest-Asyncio + HTTPX** (Automated Testing)

### Frontend
- **Next.js App Router** (React 18 / 19, TypeScript)
- **Tailwind CSS** (Thiết kế tối giản, cao cấp, responsive)
- **Lucide React** (Biểu tượng hiện đại)
- **Native Fetch & Next Image** (`remotePatterns` cho Unsplash)

---

## 📁 Cấu Trúc Thư Mục

```text
furniture-catalog/
├── backend/
│   ├── alembic/              # Async database migrations
│   ├── app/
│   │   ├── core/             # Configuration & Database connection engine
│   │   ├── models/           # SQLAlchemy Product model
│   │   ├── schemas/          # Pydantic v2 schemas
│   │   ├── services/         # Business logic layer (product_service.py)
│   │   ├── routers/          # FastAPI routes (products.py)
│   │   ├── main.py           # FastAPI entry point & CORS
│   │   └── seed.py           # Seed script (32 sản phẩm phong phú)
│   ├── tests/                # Async Pytest test suite
│   ├── requirements.txt
│   └── .env.example
├── frontend/
│   ├── app/                  # Next.js App Router (pages & components)
│   ├── components/           # UI Components (Navbar, Filters, ProductCard,...)
│   ├── lib/                  # API client, formatters, constants
│   ├── types/                # TypeScript interface declarations
│   └── package.json
├── docker-compose.yml
└── README.md
```

---

## 📋 Yêu Cầu Hệ Thống
- Python 3.12+
- Node.js 20+
- PostgreSQL 15+ (Nếu chạy thủ công)
- Docker & Docker Compose (Nếu chạy Container)

---

## 🚀 Hướng Dẫn Chạy Thủ Công (Development)

### 1. Khởi Tạo Database PostgreSQL
Mở PostgreSQL CLI hoặc pgAdmin và tạo database:
```sql
CREATE DATABASE furniture_catalog;
```

### 2. Triển Khai Backend

1. Di chuyển vào thư mục `backend`:
   ```bash
   cd backend
   ```

2. Tạo và kích hoạt môi trường ảo Python 3.12:
   - **Windows:**
     ```bash
     python -m venv .venv
     .venv\Scripts\activate
     ```
   - **Linux / macOS:**
     ```bash
     python3 -m venv .venv
     source .venv/bin/activate
     ```

3. Cài đặt các gói phụ thuộc:
   ```bash
   pip install -r requirements.txt
   ```

4. Tạo file cấu hình môi trường:
   - **Windows (PowerShell):**
     ```powershell
     Copy-Item .env.example .env
     ```
   - **Linux / macOS:**
     ```bash
     cp .env.example .env
     ```
   *(Cập nhật các thông số `DATABASE_USER`, `DATABASE_PASSWORD`, `DATABASE_HOST` trong `.env` nếu cần)*

5. Chạy Database Migration với Alembic:
   ```bash
   alembic upgrade head
   ```

6. Seed dữ liệu sản phẩm ban đầu (32 sản phẩm):
   ```bash
   python -m app.seed
   ```

7. Khởi chạy FastAPI Server:
   ```bash
   uvicorn app.main:app --reload
   ```
   - **Backend API:** `http://localhost:8000`
   - **Swagger Docs:** `http://localhost:8000/docs`

---

### 3. Triển Khai Frontend

1. Di chuyển vào thư mục `frontend`:
   ```bash
   cd ../frontend
   ```

2. Cài đặt npm packages:
   ```bash
   npm install
   ```

3. Tạo file môi trường:
   - **Windows (PowerShell):**
     ```powershell
     Copy-Item .env.local.example .env.local
     ```
   - **Linux / macOS:**
     ```bash
     cp .env.local.example .env.local
     ```

4. Khởi chạy Next.js Dev Server:
   ```bash
   npm run dev
   ```
   - **Frontend App:** `http://localhost:3000`

---

## 🐳 Hướng Dẫn Chạy Với Docker Compose

Chạy toàn bộ hệ thống (Database PostgreSQL + Backend FastAPI + Frontend Next.js) chỉ với một câu lệnh:

```bash
docker compose up --build
```

- **Frontend Website:** `http://localhost:3000`
- **Backend API Docs:** `http://localhost:8000/docs`

---

## 🧪 Chạy Kiểm Thử Automated Tests (Backend)

Di chuyển vào thư mục `backend` và thực hiện:

```bash
pytest
```

---

## 📌 Các Đường Dẫn Điều Hướng Chính

- **Trang chủ:** `/`
- **Danh sách sản phẩm:** `/products`
- **Lọc theo không gian phòng:**
  - Phòng khách: `/products?room=living-room`
  - Phòng ăn: `/products?room=dining-room`
  - Phòng ngủ: `/products?room=bedroom`
  - Phòng làm việc: `/products?room=office`
  - Ngoài trời: `/products?room=outdoor`
- **Lọc theo phụ kiện & trang trí:** `/products?sub_category=accessories`
- **Chi tiết sản phẩm:** `/product/[id]`
