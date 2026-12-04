"""Profils rsync locaux explicitement définis par l'administrateur, jamais par requête."""

from pydantic import BaseModel, ConfigDict, Field, field_validator


class BackupProfile(BaseModel):
    model_config = ConfigDict(extra="forbid")
    name: str = Field(pattern=r"^[a-z][a-z0-9-]{0,31}$")
    owner_id: int = Field(ge=1)
    root: str = Field(pattern=r"^[a-z][a-z0-9-]{0,31}$")
    path: str = Field(default="", max_length=1024)
    cron: str = "0 3 * * *"
    enabled: bool = False
    max_bytes: int = Field(default=67108864, ge=1, le=67108864)

    @field_validator("path")
    @classmethod
    def valid_path(cls, value: str) -> str:
        from app.nas_fs import parts

        parts(value)
        return value

    @field_validator("cron")
    @classmethod
    def valid_cron(cls, value: str) -> str:
        from datetime import UTC, datetime

        from apscheduler.triggers.cron import CronTrigger  # type: ignore[import-untyped]

        if (
            len(value) > 100
            or CronTrigger.from_crontab(value, timezone=UTC).get_next_fire_time(
                None, datetime.now(UTC)
            )
            is None
        ):
            raise ValueError("Cron invalide")
        return value
