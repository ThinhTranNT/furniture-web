# Triển khai production an toàn

Chỉ dùng `docker-compose.prod.yml` trên VPS. File `docker-compose.yml` dành cho máy phát triển và chỉ publish cổng trên `127.0.0.1`.

## 1. Chuẩn bị VPS

- Ubuntu LTS đã cập nhật, Docker Engine và Docker Compose plugin.
- DNS `A/AAAA` của domain trỏ về VPS.
- Firewall chỉ mở SSH, `80/tcp` và `443/tcp`. PostgreSQL `5432`, frontend `3000` và backend `8000` không được public.
- SSH dùng key; tắt đăng nhập root và mật khẩu sau khi xác nhận key hoạt động.

Nếu dùng Cloudflare, bật proxy và tạo rate-limit/WAF rule tối thiểu cho `/admin*`, `/_next/*` Server Actions và `/api/*`. Caddy giới hạn body 2 MiB nhưng không thay thế rate limiting ở edge.

## 2. Tạo cấu hình và secrets

```bash
cp .env.production.example .env
chmod 600 .env
```

Tạo **mỗi secret độc lập**; không dùng lại giá trị giữa DB, Basic Auth và API key:

```bash
openssl rand -base64 48
```

Điền đủ `POSTGRES_BOOTSTRAP_PASSWORD`, `POSTGRES_OWNER_PASSWORD`, `POSTGRES_APP_PASSWORD`, `ADMIN_PASSWORD` và `ADMIN_API_KEY` trong `.env`. Không commit `.env`.

Kiểm tra cấu hình đã render, không in nội dung secrets ra log:

```bash
docker compose -f docker-compose.prod.yml config --quiet
```

## 3. Database và migration

Ba role được tách riêng:

- `postgres`: chỉ bootstrap/quản trị khẩn cấp.
- `furniture_owner`: chạy Alembic và sở hữu schema.
- `furniture_app`: backend runtime, chỉ có CRUD và quyền sequence.

Với database mới:

```bash
docker compose -f docker-compose.prod.yml up -d db
docker compose -f docker-compose.prod.yml --profile tools run --rm migrate
```

Script `ops/postgres/init/10-app-roles.sh` tự tạo role khi volume được khởi tạo lần đầu. Nếu dùng volume đã tồn tại, sao lưu trước rồi chạy script một lần trong container DB và chạy migration. Không gắn trực tiếp data directory PostgreSQL 15 vào container PostgreSQL 18; dùng `pg_dump`/`pg_restore` để nâng phiên bản.

## 4. Khởi chạy

```bash
docker compose -f docker-compose.prod.yml up -d --build
docker compose -f docker-compose.prod.yml ps
docker compose -f docker-compose.prod.yml logs --tail=100 backend frontend caddy
```

Kiểm tra:

```bash
curl -fsS https://YOUR_DOMAIN/health
curl -I https://YOUR_DOMAIN/
```

Response phải có HSTS, `nosniff`, Referrer-Policy và Permissions-Policy; không được lộ `Server` hoặc `X-Powered-By`. CSP đang ở chế độ `Report-Only`: theo dõi vi phạm trước khi chuyển thành CSP cưỡng chế.

## 5. Sao lưu và phục hồi

Tạo backup định kỳ bằng `pg_dump --format=custom`, mã hóa và đẩy sang nơi lưu trữ ngoài VPS. Giữ ít nhất một bản theo ngày và một bản theo tuần. Ví dụ tạo dump thủ công:

```bash
docker compose -f docker-compose.prod.yml exec -T db \
  pg_dump --username postgres --format=custom furniture_catalog > furniture_catalog.dump
```

Kiểm tra phục hồi trên một database/container tạm trước khi go-live và định kỳ hằng tháng. Backup chưa được xem là hợp lệ nếu chưa thử restore.

## 6. Checklist trước khi mở traffic

- `docker compose ... config --quiet` thành công và không có port `3000`, `8000`, `5432` public.
- Migration chạy bằng `furniture_owner`; backend kết nối bằng `furniture_app`; role app có `rolsuper = false`.
- Basic Auth sai bị từ chối; Server Action sai hoặc thiếu Authorization bị từ chối ngay trong action.
- `ADMIN_API_KEY` frontend/backend khớp nhưng khác `ADMIN_PASSWORD`.
- Cloudflare/WAF rate limiting hoạt động; origin chỉ nhận traffic dự kiến nếu bạn khóa origin theo Cloudflare.
- Backup off-site và restore thử thành công.
- Dừng hoặc firewall PostgreSQL local cũ trên `0.0.0.0:5432` sau thời gian dự phòng.
- Chạy dependency audit và test theo hướng dẫn trong `README.md`.

## 7. Cập nhật và rollback

Trước mỗi lần cập nhật: tạo backup, lưu image/tag đang chạy, chạy migration rồi kiểm tra `/health`. Nếu migration không tương thích ngược, cần chuẩn bị migration downgrade hoặc kế hoạch restore; không dùng `git reset --hard` hay xóa volume DB để rollback.
