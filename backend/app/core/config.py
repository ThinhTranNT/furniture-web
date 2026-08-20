from pathlib import Path
from typing import List, Union, Optional
from urllib.parse import quote_plus
from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    APP_NAME: str = "Furniture Catalog API"
    APP_ENV: str = "development"
    DEBUG: bool = True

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
    MEDIA_PUBLIC_BASE_URL: str = "https://media.goldenocean-interior.com"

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
