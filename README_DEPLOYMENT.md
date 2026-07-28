# README - Triển Khai Production (Deployment Guide)

Tài liệu hướng dẫn các bước triển khai dự án **Simple Furniture Web** lên máy chủ VPS Production.

---

## 1. Các File Cấu Hình Sản Xuất Đã Chuẩn Bị
- `docker-compose.prod.yml`: Đóng gói Backend, Frontend, Database và **Caddy Server** (Reverse Proxy & Auto-HTTPS).
- `Caddyfile`: Cấu hình Caddy tự động xin cấp và gia hạn SSL (Let's Encrypt), route kết nối HTTPS tới Frontend (3000) & Backend API (8000).
- `.env.production.example`: Mẫu biến môi trường chuẩn HTTPS.
- `backend/Dockerfile`: Đã cập nhật non-root user và loại bỏ migration tự động.
- `frontend/Dockerfile`: Đã hỗ trợ Next.js standalone build với non-root user.

---

## 2. Hướng Dẫn Triển Khai Trên Server VPS (Khi có Domain & VPS)

### Bước 1: Chuẩn bị Server
1. Đăng nhập SSH vào VPS Ubuntu.
2. Cài đặt Docker & Docker Compose:
   ```bash
   curl -fsSL https://get.docker.com -o get-docker.sh
   sudo sh get-docker.sh
   ```

### Bước 2: Trỏ Domain Về VPS
- Vào trang quản lý tên miền, trỏ bản ghi **A Record**: `@` và `www` về IP Public của VPS.

### Bước 3: Kéo Code và Cấu Hình File Môi Trường
1. Clone dự án về VPS:
   ```bash
   git clone <link-git-cua-ban> /var/www/simple-furniture-web
   cd /var/www/simple-furniture-web
   ```
2. Tạo file `.env` cho Production:
   ```bash
   cp .env.production.example .env
   nano .env
   ```
   *Sửa các biến:*
   - `DOMAIN_NAME`: Điền tên miền của bạn (ví dụ `furniture.com`).
   - `POSTGRES_PASSWORD`: Điền mật khẩu DB mạnh.
   - `NEXT_PUBLIC_API_URL`: `https://furniture.com` (Origin gốc, vì Frontend code tự nối `/api/products`).
   - `BACKEND_CORS_ORIGINS`: `https://furniture.com`

### Bước 4: Chạy Migration Cấu Trúc Database Trước
Khởi chạy container DB tạm thời và thực thi lệnh Alembic migration để tạo bảng trước khi bật hệ thống:
```bash
docker compose -f docker-compose.prod.yml run --rm backend alembic upgrade head
```

### Bước 5: Khởi Chạy Toàn Bộ Ứng Dụng với Caddy Auto-HTTPS
```bash
docker compose -f docker-compose.prod.yml up -d
```
> **Lưu ý:** Caddy container sẽ tự động giao tiếp với Let's Encrypt để cấp SSL HTTPS hợp lệ cho `DOMAIN_NAME` ngay khi container khởi chạy mà **KHÔNG cần cài Certbot hay cấu hình gì thêm**.

### (Tùy chọn) Chạy Seed Dữ Liệu Ban Đầu Thủ Công
Nếu trang web mới tinh và bạn muốn thêm dữ liệu sản phẩm mẫu:
```bash
docker compose -f docker-compose.prod.yml exec backend python -m app.seed
```

---
*Chúc bạn triển khai ứng dụng thành công!*
