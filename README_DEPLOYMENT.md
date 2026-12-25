# Triển khai production an toàn

Chỉ dùng `docker-compose.prod.yml` trên VPS. File `docker-compose.yml` dành cho máy phát triển và chỉ publish cổng trên `127.0.0.1`.

## 1. Chuẩn bị VPS

- Ubuntu LTS đã cập nhật, Docker Engine và Docker Compose plugin.
- DNS `A/AAAA` của domain trỏ về VPS.
- Firewall chỉ mở SSH, `80/tcp` và `443/tcp`. PostgreSQL `5432`, frontend `3000` và backend `8000` không được public.
- SSH dùng key; tắt đăng nhập root và mật khẩu sau khi xác nhận key hoạt động.

Nếu dùng Cloudflare, bật proxy và tạo rate-limit/WAF rule cho các đường dẫn admin thực tế: `/vi/admin/*`, `/en/admin/*`, `/km/admin/*`; giới hạn riêng các request `POST`, `PATCH`, `DELETE` tới `/api/products*`. Server Actions gửi `POST` tới route trang admin, không chỉ tới `/_next/*`. Bắt đầu ở chế độ log/challenge, sau đó mới block khi đã chọn được ngưỡng phù hợp. Nên giới hạn thêm `POST /api/contact-clicks` theo IP ở edge: ứng dụng cố ý không nhìn IP khách nên chỉ có giới hạn chung.

Caddy giới hạn body 2 MiB nhưng không thay thế rate limiting ở edge.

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

`DOMAIN_NAME`, `BACKEND_CORS_ORIGINS` và `NEXT_PUBLIC_API_URL` phải cùng trỏ về domain chính. `MEDIA_PUBLIC_BASE_URL` phải là một origin HTTP(S) ở dạng chuẩn, không có dấu `/` cuối, path, query hoặc fragment. Production dùng media server ngoài VPS ứng dụng; thư mục `media/` bị Git ignore và không cần copy lên VPS này. Hãy sao lưu media server riêng.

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
docker compose -f docker-compose.prod.yml --profile tools run --rm migrate python -m app.seed --reference-only
```

Lệnh cuối tạo danh mục và phòng để chọn khi thêm sản phẩm, không thêm sản phẩm mẫu và không đổi danh mục đã có. Bỏ qua lệnh này nếu phục hồi từ backup.

Nếu chuyển dữ liệu từ backup, chỉ restore vào volume/database production vừa tạo và còn rỗng:

```bash
sh ops/postgres/verify-backup.sh backups/furniture.dump
docker compose -f docker-compose.prod.yml up -d db
docker compose -f docker-compose.prod.yml exec -T db sh -eu -c '
  export PGPASSWORD="$(cat /run/secrets/postgres_owner_password)"
  exec pg_restore --exit-on-error --no-owner --no-acl \
    --username furniture_owner --dbname "$POSTGRES_DB"
' < backups/furniture.dump
docker compose -f docker-compose.prod.yml --profile tools run --rm migrate
```

Không chạy lệnh restore trên database đã có bảng/dữ liệu. `verify-backup.sh` chỉ dùng PostgreSQL tạm trong RAM và tự xóa container kiểm tra.

Script `ops/postgres/init/10-app-roles.sh` tự tạo role khi volume được khởi tạo lần đầu. Nếu dùng volume đã tồn tại, sao lưu trước rồi chạy script một lần trong container DB và chạy migration. Không gắn trực tiếp data directory PostgreSQL 15 vào container PostgreSQL 18; dùng `pg_dump`/`pg_restore` để nâng phiên bản.

## 4. Khởi chạy

```bash
docker compose -f docker-compose.prod.yml pull db
docker compose -f docker-compose.prod.yml build --pull backend frontend caddy
docker compose -f docker-compose.prod.yml up -d
docker compose -f docker-compose.prod.yml ps
docker compose -f docker-compose.prod.yml logs --tail=100 backend frontend caddy
```

Image Caddy được build từ source `v2.11.4` bằng Go 1.26.6 và cập nhật `x/net`/gRPC vì image chính thức cùng phiên bản còn CVE đã có bản vá. Caddy chạy non-root với duy nhất capability `NET_BIND_SERVICE`. Khi image chính thức mới hơn đã sạch scanner, có thể bỏ Dockerfile tạm này và quay lại official image.

Quét image trước khi mở traffic:

```bash
docker scout quickview simplefurnitureweb-frontend
docker scout quickview simplefurnitureweb-backend
docker scout quickview simplefurnitureweb-caddy:2.11.4-patched
docker scout quickview postgres:18-alpine3.24
```

Kiểm tra:

```bash
curl -fsS https://YOUR_DOMAIN/health
curl -I https://YOUR_DOMAIN/
```

Response phải có HSTS, `nosniff`, Referrer-Policy và Permissions-Policy; không được lộ `Server` hoặc `X-Powered-By`. CSP đang ở chế độ `Report-Only`: theo dõi vi phạm trước khi chuyển thành CSP cưỡng chế.

### Đếm lượt bấm nút liên hệ

Migration `002_contact_clicks` tạo bảng `contact_clicks`; role `furniture_app` tự có quyền nhờ default privileges trong `10-app-roles.sh`. Chạy `migrate` **trước** khi khởi động backend mới.

- Chỉ lưu tổng theo sản phẩm, kênh, ngôn ngữ và ngày (giờ Campuchia). Caddy không ghi access log cho `/api/contact-clicks`. Ngoại lệ: khi backend không chạy, log lỗi của Caddy vẫn ghi IP của request bị lỗi, như với mọi đường dẫn khác.
- Backend chỉ nhận lượt bấm có `Origin` nằm trong `BACKEND_CORS_ORIGINS`. Nếu giá trị này sai domain, web vẫn chạy bình thường nhưng **không đếm được gì**; sau deploy hãy bấm thử một nút và xem tab *Lượt bấm liên hệ*.
- Giới hạn: 20 lượt/phút mỗi sản phẩm, 120 lượt/phút toàn web, 300 lượt/ngày cho mỗi sản phẩm + kênh + ngôn ngữ. Các giới hạn này làm chậm chứ không ngăn hẳn người cố tình bơm số; người đó cũng có thể chiếm hết hạn mức khiến lượt bấm thật bị bỏ qua.
- Chuyển sản phẩm vào Thùng rác giữ nguyên lượt bấm; xóa vĩnh viễn mới xóa lượt bấm của sản phẩm đó.

### Thùng rác và ẩn sản phẩm

Migration `003_product_trash` thêm cột `is_hidden` và `trashed_at`; sản phẩm đang có vẫn hiện bình thường. Chạy `migrate` **trước** khi khởi động backend mới.

**Khi quay về phiên bản cũ:** phiên bản cũ không biết hai cột này nên sẽ hiện mọi sản phẩm đã ẩn hoặc đã xóa cho khách. Vì vậy không được chỉ đổi image backend về bản cũ. Hãy sao lưu, dừng backend, rồi dùng image **mới** (có file migration) để chạy downgrade trước khi khởi động bản cũ:

```bash
docker compose -f docker-compose.prod.yml --profile tools run --rm migrate alembic downgrade 002_contact_clicks
```

Lệnh này **tự dừng và không đổi gì** nếu còn sản phẩm ẩn hoặc trong Thùng rác. Khi đó hãy khôi phục, xóa vĩnh viễn hoặc hiện chúng trong trang quản trị; hoặc chọn rõ ngay sau chữ `alembic`:

- `-x trashed=erase`: xóa vĩnh viễn toàn bộ Thùng rác, kể cả lượt bấm. Không thể khôi phục trừ khi có backup.
- `-x hidden=show`: chấp nhận cho khách thấy các sản phẩm đang ẩn.

### Tải ảnh từ trang quản trị

Ảnh tải lên được lưu thẳng vào Cloudflare R2, không nằm trên VPS. Thêm vào `.env` (xem `.env.production.example`):

| Tên | Giá trị |
| --- | --- |
| `R2_ACCOUNT_ID` | Account ID của Cloudflare |
| `R2_ACCESS_KEY_ID`, `R2_SECRET_ACCESS_KEY` | R2 API token chỉ có quyền *Object Read & Write* trên đúng bucket ảnh. Compose chuyển vào container dưới dạng secret file (`*_FILE`), không phải biến môi trường |
| `R2_BUCKET` | Tên bucket |
| `R2_PREFIX` | Thư mục trong bucket, mặc định `media/products`. **Phân biệt chữ hoa/thường** |

- **Khi cập nhật từ bản cũ, phải thêm các dòng này vào `.env` trước khi deploy, kể cả khi để trống**; thiếu thì Compose dừng ngay và không đụng vào container đang chạy.
- Để trống cả bốn giá trị đầu: nút tải ảnh báo chưa cấu hình, phần còn lại của trang quản trị vẫn chạy. Điền thiếu một phần: báo rõ tên giá trị còn thiếu.
- File `<tên>` được lưu ở `R2_PREFIX/<tên>` và phải mở được tại `MEDIA_PUBLIC_BASE_URL/media/products/<tên>`. Dùng đúng `R2_PREFIX` đã dùng cho `backend/scripts/upload_product_images_to_r2.py`. Sau deploy, tải thử một ảnh, bấm Lưu rồi mở trang sản phẩm để kiểm tra.
- Mỗi ảnh là một request `POST` tới trang admin. Rate limit/WAF ở Cloudflare cho `/*/admin/*` phải cho phép vài trăm `POST` trong vài phút từ một người, nếu không tải hàng loạt sẽ bị chặn giữa chừng (có thể bấm thử lại).
- Bỏ hoặc thay ảnh, xóa sản phẩm, hay bấm Hủy sau khi chọn ảnh đều **không xóa file** trong R2. File thừa chỉ tốn dung lượng; không tự dọn vì cùng một ảnh có thể đang dùng ở chỗ khác.

## 5. Sao lưu và phục hồi

Tạo backup định kỳ bằng script dùng role `furniture_owner`, tự lấy đúng `$POSTGRES_DB`, bỏ owner/ACL cũ và kiểm tra archive trước khi hoàn tất:

```bash
sh ops/postgres/backup.sh backups/furniture-$(date -u +%Y%m%dT%H%M%SZ).dump
sh ops/postgres/verify-backup.sh backups/furniture-YYYYMMDDTHHMMSSZ.dump
```

Mã hóa và đẩy backup sang nơi lưu trữ ngoài VPS. Giữ ít nhất một bản theo ngày và một bản theo tuần. Chạy restore test định kỳ hằng tháng; backup chưa được xem là hợp lệ nếu chưa thử restore.

## 6. Checklist trước khi mở traffic

- `docker compose ... config --quiet` thành công và không có port `3000`, `8000`, `5432` public.
- Frontend dùng Node.js LTS còn hỗ trợ; Caddy/PostgreSQL/base image đã được pull mới và quét lại bằng Docker Scout ngay trước deploy.
- Migration chạy bằng `furniture_owner`; backend kết nối bằng `furniture_app`; role app có `rolsuper = false`.
- Basic Auth sai bị từ chối; Server Action sai hoặc thiếu Authorization bị từ chối ngay trong action.
- `ADMIN_API_KEY` frontend/backend khớp nhưng khác `ADMIN_PASSWORD`.
- Cloudflare/WAF rate limiting hoạt động; origin chỉ nhận traffic dự kiến nếu bạn khóa origin theo Cloudflare.
- Backup off-site và restore thử thành công.
- Dừng hoặc firewall PostgreSQL local cũ trên `0.0.0.0:5432` sau thời gian dự phòng.
- Chạy dependency audit và test theo hướng dẫn trong `README.md`.

## 7. Cập nhật và rollback

Trước mỗi lần cập nhật: tạo backup, lưu image/tag đang chạy, chạy migration rồi kiểm tra `/health`. Nếu migration không tương thích ngược, cần chuẩn bị migration downgrade hoặc kế hoạch restore; không dùng `git reset --hard` hay xóa volume DB để rollback.
