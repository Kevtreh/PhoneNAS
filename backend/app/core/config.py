"""Configuration applicative — variables d'environnement (préfixe ``PHONENAS_``).

Aucun secret n'est lu depuis le code ; voir ``.env.example``.
"""

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="PHONENAS_", env_file=".env", extra="ignore")

    env: str = "development"
    secret_key: str = ""  # vide en dev ; obligatoire en production (vérifié au démarrage Phase 1)
    database_url: str = "sqlite+aiosqlite:///./phonenas.db"
    access_token_ttl_min: int = 15
    refresh_token_ttl_days: int = 30
    log_level: str = "INFO"


settings = Settings()
