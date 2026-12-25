"""Where uploaded product photos are kept: Cloudflare R2 when configured, else the local media folder."""
import logging
import os
from functools import lru_cache
from pathlib import Path
from typing import Protocol

import boto3
from botocore.config import Config
from botocore.exceptions import BotoCoreError, ClientError

from app.core.config import settings

logger = logging.getLogger("photo_storage")

NOT_READY = "Chưa tải ảnh lên được: "


class StorageUnavailable(Exception):
    """Nothing can be stored until someone fixes the settings."""


class StorageError(Exception):
    """This one photo was not stored; trying again may work."""


class PhotoStorage(Protocol):
    def save(self, name: str, content: bytes, content_type: str) -> None: ...


class LocalStorage:
    def __init__(self, folder: Path):
        self.folder = folder

    def save(self, name: str, content: bytes, content_type: str) -> None:
        path = self.folder / name
        try:
            # "x" refuses to replace a file that is already there.
            with path.open("xb") as file:
                file.write(content)
        except FileExistsError as exc:
            raise StorageError("Trùng tên file ảnh. Hãy thử lại.") from exc
        except OSError as exc:
            logger.error("Cannot write to the media folder: %s", exc)
            # Reached only when this call created the file or none exists, never for another photo.
            path.unlink(missing_ok=True)
            raise StorageError("Không ghi được ảnh vào thư mục của website (có thể đã đầy ổ đĩa).") from exc


class R2Storage:
    def __init__(self, client, bucket: str, prefix: str):
        self.client, self.bucket, self.prefix = client, bucket, prefix.strip("/")

    def save(self, name: str, content: bytes, content_type: str) -> None:
        try:
            self.client.put_object(
                Bucket=self.bucket,
                Key=f"{self.prefix}/{name}",
                Body=content,
                ContentType=content_type,
                # Names are never reused, so browsers may keep the photo.
                CacheControl="public, max-age=31536000, immutable",
            )
        except (BotoCoreError, ClientError) as exc:
            logger.error("Cannot store a photo in R2: %s", exc)
            raise StorageError("Kho ảnh Cloudflare R2 không nhận ảnh. Hãy thử lại; nếu vẫn lỗi, kiểm tra khóa R2.") from exc


def r2_endpoint(account_id: str) -> str:
    return f"https://{account_id}.r2.cloudflarestorage.com"


@lru_cache(maxsize=1)
def _r2_client(endpoint: str, access_key_id: str, secret_access_key: str):
    return boto3.session.Session().client(
        "s3",
        endpoint_url=endpoint,
        aws_access_key_id=access_key_id,
        aws_secret_access_key=secret_access_key,
        region_name="auto",
        config=Config(
            connect_timeout=5,
            read_timeout=20,
            retries={"total_max_attempts": 3, "mode": "standard"},
            request_checksum_calculation="when_required",
            response_checksum_validation="when_required",
        ),
    )


def _optional_secret(value: str, file: str | None) -> str:
    """Compose always names the R2 secret files but creates none for an empty value: R2 is not used."""
    try:
        return (Path(file).read_text(encoding="utf-8") if file else value).strip()
    except FileNotFoundError:
        return ""


def get_storage() -> PhotoStorage:
    try:
        r2 = {
            "R2_ACCOUNT_ID": settings.R2_ACCOUNT_ID.strip(),
            "R2_ACCESS_KEY_ID": _optional_secret(settings.R2_ACCESS_KEY_ID, settings.R2_ACCESS_KEY_ID_FILE),
            "R2_SECRET_ACCESS_KEY": _optional_secret(settings.R2_SECRET_ACCESS_KEY, settings.R2_SECRET_ACCESS_KEY_FILE),
            "R2_BUCKET": settings.R2_BUCKET.strip(),
        }
    except (OSError, ValueError) as exc:
        logger.error("Cannot read an R2 secret file: %s", exc)
        raise StorageUnavailable(f"{NOT_READY}không đọc được file khóa của Cloudflare R2.") from exc
    if any(r2.values()):
        # Half a configuration is a mistake: do not quietly store photos somewhere else.
        r2["R2_PREFIX"] = settings.R2_PREFIX.strip().strip("/")
        r2["MEDIA_PUBLIC_BASE_URL"] = settings.MEDIA_PUBLIC_BASE_URL.strip()
        missing = [name for name, value in r2.items() if not value]
        if missing:
            raise StorageUnavailable(f"{NOT_READY}Cloudflare R2 còn thiếu cấu hình {', '.join(missing)}.")
        try:
            client = _r2_client(
                r2_endpoint(r2["R2_ACCOUNT_ID"]), r2["R2_ACCESS_KEY_ID"], r2["R2_SECRET_ACCESS_KEY"]
            )
        except (BotoCoreError, ValueError) as exc:
            raise StorageUnavailable(f"{NOT_READY}cấu hình Cloudflare R2 không hợp lệ.") from exc
        return R2Storage(client, r2["R2_BUCKET"], r2["R2_PREFIX"])

    folder = settings.product_media_dir
    if not folder.is_dir():
        raise StorageUnavailable(f"{NOT_READY}chưa cấu hình kho ảnh Cloudflare R2 và cũng không có thư mục ảnh trên máy chủ.")
    if not os.access(folder, os.W_OK):
        raise StorageUnavailable(f"{NOT_READY}thư mục ảnh trên máy chủ chỉ cho đọc, không cho ghi.")
    return LocalStorage(folder)
