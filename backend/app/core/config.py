"""Configuration applicative — variables d'environnement (préfixe ``PHONENAS_``).

Aucun secret n'est lu depuis le code ; voir ``.env.example``.
"""

import re
from typing import Literal

from pydantic import Field, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

from app.check_config import Check


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="PHONENAS_", env_file=".env", extra="ignore")

    health_checks_enabled: bool = False
    health_checks: tuple[Check, ...] = Field(default=(), max_length=8)

    @model_validator(mode="after")
    def unique_checks(self) -> "Settings":
        if len({check.name for check in self.health_checks}) != len(self.health_checks):
            raise ValueError("Identifiants des sondes dupliqués")
        for names in (self.supervised_services, self.managed_services):
            if (
                len(names) > 8
                or len(set(names)) != len(names)
                or any(not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9-]{0,63}", n) for n in names)
            ):
                raise ValueError("Noms services invalides, dupliqués ou plus de huit")
        return self

    env: str = "development"
    secret_key: str = Field(
        default="", repr=False
    )  # vide en dev ; obligatoire en production (vérifié au démarrage Phase 1)
    database_url: str = Field(default="sqlite+aiosqlite:///./phonenas.db", repr=False)
    access_token_ttl_min: int = 15
    refresh_token_ttl_days: int = 30
    log_level: str = "INFO"
    latency_host: str | None = Field(default=None, max_length=253, pattern=r"^[A-Za-z0-9.-]+$")
    latency_port: int = Field(default=443, ge=1, le=65535)
    service_log_formats: dict[str, Literal["safe-json", "http-common", "sshd", "runit-status"]] = (
        Field(default_factory=dict)
    )
    service_log_paths: dict[str, str] = Field(default_factory=dict)
    managed_log_directory: str = Field(default="", repr=False)
    managed_log_max_bytes: int = Field(default=1048576, ge=1024, le=16777216)
    managed_log_backups: int = Field(default=7, ge=1, le=30)
    managed_log_retention_days: int = Field(default=30, ge=1, le=365)
    maintenance_backup_directory: str = Field(default="", repr=False)
    maintenance_backup_max_bytes: int = Field(default=134217728, ge=1048576, le=536870912)
    maintenance_backup_max_files: int = Field(default=7, ge=1, le=30)
    maintenance_jobs_enabled: bool = False
    cleanup_enabled: bool = False
    cleanup_root_types: dict[str, Literal["selective", "cache", "temporary", "logs"]] = Field(
        default_factory=dict
    )
    cleanup_roots: dict[str, str] = Field(default_factory=dict)
    automations_enabled: bool = False
    auto_repair_enabled: bool = False
    service_actions_enabled: bool = False
    managed_services: tuple[str, ...] = ()
    supervised_services: tuple[str, ...] = ()
    notification_tests_enabled: bool = False
    notifications_enabled: bool = False
    smtp_host: str = Field(default="", repr=False, max_length=253)
    smtp_port: int = Field(default=465, ge=1, le=65535)
    smtp_username: str = Field(default="", repr=False)
    smtp_password: str = Field(default="", repr=False)
    smtp_from: str = Field(default="", repr=False, max_length=254)
    smtp_to: str = Field(default="", repr=False, max_length=254)
    sms_to: str = Field(default="", repr=False, max_length=16)
    ntfy_url: str = Field(default="", repr=False, max_length=2048)
    ntfy_token: str = Field(default="", repr=False)
    telegram_bot_token: str = Field(default="", repr=False)
    telegram_chat_id: str = Field(default="", repr=False)
    temperature_duration_s: float = Field(default=0, ge=0, le=3600)
    storage_paths: tuple[str, ...] = Field(default=(), max_length=8)
    temperature_threshold: float = Field(default=60, ge=20, le=120)


settings = Settings()
