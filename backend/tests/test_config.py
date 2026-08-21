import pytest

from app.core.config import Settings


def test_settings_prefer_secret_files(tmp_path):
    database_secret = tmp_path / "database-password"
    admin_secret = tmp_path / "admin-key"
    database_secret.write_text("db-secret\n", encoding="utf-8")
    admin_secret.write_text("admin-secret\n", encoding="utf-8")

    config = Settings(
        _env_file=None,
        APP_DEBUG=False,
        DATABASE_PASSWORD="environment-value",
        DATABASE_PASSWORD_FILE=str(database_secret),
        ADMIN_API_KEY="environment-value",
        ADMIN_API_KEY_FILE=str(admin_secret),
    )

    assert config.database_password == "db-secret"
    assert config.admin_api_key == "admin-secret"


def test_empty_admin_secret_fails_closed(tmp_path):
    secret = tmp_path / "empty-admin-key"
    secret.write_text("\n", encoding="utf-8")
    config = Settings(_env_file=None, APP_DEBUG=False, ADMIN_API_KEY_FILE=str(secret))
    with pytest.raises(ValueError, match="ADMIN_API_KEY is not configured"):
        _ = config.admin_api_key
