"""Configuration applicative — variables d'environnement (préfixe ``PHONENAS_``).

Aucun secret n'est lu depuis le code ; voir ``.env.example``.
"""

import re
from pathlib import Path
from typing import Literal

from pydantic import Field, SecretStr, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

from app.backup_config import BackupProfile
from app.check_config import Check


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_prefix="PHONENAS_", env_file=".env", extra="ignore", hide_input_in_errors=True
    )

    totp_secrets: dict[int, SecretStr] = Field(default_factory=dict, repr=False)
    nas_backups_enabled: bool = False
    nas_backup_directory: str = Field(default="", repr=False)
    nas_backup_profiles: tuple[BackupProfile, ...] = Field(default=(), max_length=8)
    nas_backup_max_snapshots: int = Field(default=32, ge=1, le=128)
    nas_trash_retention_days: int = Field(default=30, ge=1, le=365)
    nas_webdav_enabled: bool = False
    nas_shares_enabled: bool = False
    nas_enabled: bool = False
    nas_roots: dict[str, str] = Field(default_factory=dict, repr=False)
    nas_user_quotas: dict[int, int] = Field(default_factory=dict)
    nas_default_quota_bytes: int = Field(default=1073741824, ge=1048576, le=1099511627776)
    nas_upload_max_bytes: int = Field(default=67108864, ge=1, le=1073741824)
    health_checks_enabled: bool = False
    health_checks: tuple[Check, ...] = Field(default=(), max_length=8)

    @model_validator(mode="after")
    def unique_checks(self) -> "Settings":
        if len(self.totp_secrets) > 128 or any(
            user_id < 1 or not re.fullmatch(r"[A-Z2-7]{32}", secret.get_secret_value())
            for user_id, secret in self.totp_secrets.items()
        ):
            raise ValueError("Configuration TOTP invalide (IDs positifs, secrets base32 160 bits)")
        if len({check.name for check in self.health_checks}) != len(self.health_checks):
            raise ValueError("Identifiants des sondes dupliqués")
        for names in (self.supervised_services, self.managed_services):
            if (
                len(names) > 8
                or len(set(names)) != len(names)
                or any(not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9-]{0,63}", n) for n in names)
            ):
                raise ValueError("Noms services invalides, dupliqués ou plus de huit")
        if len(self.nas_roots) > 8 or any(
            not re.fullmatch(r"[a-z][a-z0-9-]{0,31}", key)
            or not Path(value).is_absolute()
            or ".." in Path(value).parts
            for key, value in self.nas_roots.items()
        ):
            raise ValueError("Racines NAS invalides")
        if len({p.name for p in self.nas_backup_profiles}) != len(self.nas_backup_profiles):
            raise ValueError("Profils sauvegarde dupliqués")
        if any(p.root not in self.nas_roots for p in self.nas_backup_profiles):
            raise ValueError("Racine sauvegarde inconnue")
        if self.nas_backup_directory:
            backup = Path(self.nas_backup_directory)
            if not backup.is_absolute() or ".." in backup.parts:
                raise ValueError("Destination sauvegarde absolue requise")
            for value in [
                *self.nas_roots.values(),
                str(Path.home()),
                str(Path.cwd()),
                str(Path(__file__).resolve().parents[3]),
            ]:
                other = Path(value)
                if backup == other or backup in other.parents or other in backup.parents:
                    raise ValueError("Destination sauvegarde chevauchante")
        roots = [Path(value) for value in self.nas_roots.values()]
        protected = [Path.cwd(), Path.home(), Path(__file__).resolve().parents[3]]
        protected += [Path(value) for value in self.cleanup_roots.values()]
        protected += [
            Path(value)
            for value in (self.managed_log_directory, self.maintenance_backup_directory)
            if value
        ]
        for index, root in enumerate(roots):
            if any(
                root == other or root in other.parents or other in root.parents
                for other in [*roots[:index], *protected]
            ):
                raise ValueError("Racine NAS chevauche un emplacement protégé")
        if any(
            key < 1 or not 1 <= value <= 1099511627776
            for key, value in self.nas_user_quotas.items()
        ):
            raise ValueError("Quota NAS invalide")
        return self

    env: str = "development"
    secret_key: str = Field(
        default="", repr=False
    )  # vide en dev ; obligatoire en production (vérifié au démarrage Phase 1)
    database_url: str = Field(default="sqlite+aiosqlite:///./phonenas.db", repr=False)
    access_token_ttl_min: int = Field(default=15, ge=1, le=15)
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
