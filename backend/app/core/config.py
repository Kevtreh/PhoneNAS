"""Configuration applicative — variables d'environnement (préfixe ``PHONENAS_``).

ADR-10 : plus de ``pydantic-settings`` (indisponible sur Termux avec Pydantic v1).
Un ``dataclass`` lit ``os.environ`` et, à défaut, le fichier ``.env`` local.
Aucun secret n'est lu depuis le code ; voir ``.env.example``.
"""

from __future__ import annotations

import os
from dataclasses import dataclass, field

_PREFIX = "PHONENAS_"


def _load_env_file(path: str = ".env") -> None:
    """Charge les clés ``PHONENAS_*`` d'un fichier .env sans écraser l'environnement."""
    try:
        with open(path, encoding="utf-8") as handle:
            for raw_line in handle:
                line = raw_line.strip()
                if not line or line.startswith("#") or "=" not in line:
                    continue
                key, value = line.split("=", 1)
                key = key.strip()
                if not key.startswith(_PREFIX):
                    continue
                os.environ.setdefault(key, value.strip().strip('"').strip("'"))
    except FileNotFoundError:
        return


def _get(name: str, default: str) -> str:
    return os.environ.get(_PREFIX + name, default)


def _get_int(name: str, default: int) -> int:
    raw = _get(name, str(default))
    try:
        return int(raw)
    except ValueError as exc:
        raise ValueError(f"{_PREFIX}{name} doit être un entier, reçu : {raw!r}") from exc


_load_env_file()


@dataclass(frozen=True)
class Settings:
    """Valeurs de configuration, figées après lecture de l'environnement."""

    env: str = field(default_factory=lambda: _get("ENV", "development"))
    secret_key: str = field(default_factory=lambda: _get("SECRET_KEY", ""))
    database_url: str = field(
        default_factory=lambda: _get("DATABASE_URL", "sqlite+aiosqlite:///./phonenas.db")
    )
    access_token_ttl_min: int = field(default_factory=lambda: _get_int("ACCESS_TOKEN_TTL_MIN", 15))
    refresh_token_ttl_days: int = field(
        default_factory=lambda: _get_int("REFRESH_TOKEN_TTL_DAYS", 30)
    )
    log_level: str = field(default_factory=lambda: _get("LOG_LEVEL", "INFO"))


settings = Settings()
