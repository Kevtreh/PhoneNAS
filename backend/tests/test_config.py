import pytest

from app.core.config import Settings


def test_settings_defaults_without_env(monkeypatch: pytest.MonkeyPatch) -> None:
    for key in (
        "PHONENAS_ENV",
        "PHONENAS_SECRET_KEY",
        "PHONENAS_DATABASE_URL",
        "PHONENAS_ACCESS_TOKEN_TTL_MIN",
        "PHONENAS_REFRESH_TOKEN_TTL_DAYS",
        "PHONENAS_LOG_LEVEL",
    ):
        monkeypatch.delenv(key, raising=False)

    settings = Settings()
    assert settings.env == "development"
    assert settings.secret_key == ""
    assert settings.database_url == "sqlite+aiosqlite:///./phonenas.db"
    assert settings.access_token_ttl_min == 15
    assert settings.refresh_token_ttl_days == 30
    assert settings.log_level == "INFO"


def test_settings_reads_env_and_casts_int(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("PHONENAS_ENV", "production")
    monkeypatch.setenv("PHONENAS_SECRET_KEY", "test-secret")
    monkeypatch.setenv("PHONENAS_DATABASE_URL", "sqlite+aiosqlite:///:memory:")
    monkeypatch.setenv("PHONENAS_ACCESS_TOKEN_TTL_MIN", "5")
    monkeypatch.setenv("PHONENAS_REFRESH_TOKEN_TTL_DAYS", "7")
    monkeypatch.setenv("PHONENAS_LOG_LEVEL", "DEBUG")

    settings = Settings()
    assert settings.env == "production"
    assert settings.secret_key == "test-secret"
    assert settings.database_url == "sqlite+aiosqlite:///:memory:"
    assert settings.access_token_ttl_min == 5
    assert settings.refresh_token_ttl_days == 7
    assert settings.log_level == "DEBUG"


def test_settings_rejects_invalid_int(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("PHONENAS_ACCESS_TOKEN_TTL_MIN", "not-an-int")
    with pytest.raises(ValueError, match="PHONENAS_ACCESS_TOKEN_TTL_MIN"):
        Settings()
