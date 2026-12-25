from pathlib import Path
from typing import List, Union, Optional
from urllib.parse import quote_plus
from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    APP_NAME: str = "Furniture Catalog API"
    APP_ENV: str = "development"
    APP_DEBUG: bool = True

    DATABASE_HOST: str = "localhost"
    DATABASE_PORT: int = 5432
    DATABASE_USER: str = "furniture_app"
    DATABASE_PASSWORD: str = ""
    DATABASE_PASSWORD_FILE: Optional[str] = None
    DATABASE_NAME: str = "furniture_catalog"

    # Optional explicit database URL (e.g. for SQLite local dev fallback)
    DATABASE_URL: Optional[str] = None

    BACKEND_CORS_ORIGINS: Union[str, List[str]] = "http://localhost:3000,http://127.0.0.1:3000"
    ADMIN_API_KEY: str = ""
    ADMIN_API_KEY_FILE: Optional[str] = None
    PRODUCT_MEDIA_DIR: str = ""
    MEDIA_PUBLIC_BASE_URL: str = ""

    # Cloudflare R2 for uploaded photos; the same names as scripts/upload_product_images_to_r2.py.
    R2_ACCOUNT_ID: str = ""
    R2_ACCESS_KEY_ID: str = ""
    R2_ACCESS_KEY_ID_FILE: Optional[str] = None
    R2_SECRET_ACCESS_KEY: str = ""
    R2_SECRET_ACCESS_KEY_FILE: Optional[str] = None
    R2_BUCKET: str = ""
    R2_PREFIX: str = "media/products"

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore"
    )

    @property
    def cors_origins(self) -> List[str]:
        if isinstance(self.BACKEND_CORS_ORIGINS, str):
            return [origin.strip() for origin in self.BACKEND_CORS_ORIGINS.split(",") if origin.strip()]
        return self.BACKEND_CORS_ORIGINS

    @staticmethod
    def _secret(value: str, file: Optional[str], name: str) -> str:
        secret = Path(file).read_text(encoding="utf-8").rstrip() if file else value
        if not secret:
            raise ValueError(f"{name} is not configured")
        return secret

    @property
    def database_password(self) -> str:
        return self._secret(self.DATABASE_PASSWORD, self.DATABASE_PASSWORD_FILE, "DATABASE_PASSWORD")

    @property
    def admin_api_key(self) -> str:
        return self._secret(self.ADMIN_API_KEY, self.ADMIN_API_KEY_FILE, "ADMIN_API_KEY")

    @property
    def product_media_dir(self) -> Path:
        """The folder served at /media/products."""
        if self.PRODUCT_MEDIA_DIR:
            return Path(self.PRODUCT_MEDIA_DIR).resolve()
        return Path(__file__).resolve().parents[3] / "media" / "cleaned"

    @property
    def async_database_url(self) -> str:
        # In Docker Compose environment (DATABASE_HOST == 'db'), ALWAYS force PostgreSQL URL
        if self.DATABASE_HOST == "db":
            return (
                f"postgresql+asyncpg://{quote_plus(self.DATABASE_USER)}:{quote_plus(self.database_password)}"
                f"@{self.DATABASE_HOST}:{self.DATABASE_PORT}/{self.DATABASE_NAME}"
            )

        if self.DATABASE_URL and self.DATABASE_URL.strip():
            return self.DATABASE_URL.strip()

        return (
            f"postgresql+asyncpg://{quote_plus(self.DATABASE_USER)}:{quote_plus(self.database_password)}"
            f"@{self.DATABASE_HOST}:{self.DATABASE_PORT}/{self.DATABASE_NAME}"
        )

settings = Settings()
