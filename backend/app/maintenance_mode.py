"""Mode durable, snapshot préalable ; aucune commande de reboot ou restart applicatif."""

import asyncio
import logging
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import update

from app.core.auth import CurrentUser, require_admin
from app.core.config import settings
from app.core.database import Audit, MaintenanceState, Session, User
from app.sqlite_backup import Receipt, snapshot

router = APIRouter(prefix="/api/v1/maintenance/mode", tags=["maintenance"])
Admin = Annotated[User, Depends(require_admin)]
lock = asyncio.Lock()


@dataclass
class Cache:
    enabled: bool = True  # Fail closed jusqu'à load() au démarrage.


state = Cache()


class View(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    enabled: bool = False
    version: int = 0
    backup_status: str = "none"
    backup_configured: bool = False
    backup_at: datetime | None = None
    backup_bytes: int | None = None


def view(row: MaintenanceState | None) -> View:
    result = View.model_validate(row) if row else View()
    result.backup_configured = bool(settings.maintenance_backup_directory)
    return result


class Confirmation(BaseModel):
    model_config = ConfigDict(extra="forbid")
    version: int = Field(ge=0)
    confirm: bool


class Change(Confirmation):
    enabled: bool


async def load() -> None:
    async with Session() as db:
        row = await db.get(MaintenanceState, 1)
        if row and row.backup_status == "running":
            row.backup_status = "unknown"
            db.add(Audit(action="maintenance.backup", target="database", status="unknown"))
            await db.commit()
        state.enabled = bool(row and row.enabled)


@router.get("", response_model=View)
async def status(user: CurrentUser) -> View:
    async with Session() as db:
        row = await db.get(MaintenanceState, 1)
        return view(row)


@router.put("", response_model=View)
async def change(body: Change, user: Admin, request: Request) -> View:
    if not body.confirm:
        raise HTTPException(422, "Confirmation explicite requise")
    if lock.locked():
        raise HTTPException(409, "Opération maintenance en cours")
    async with lock, Session() as db:
        actor = await db.get(User, user.id)
        if not actor or not actor.is_active or actor.role != "admin":
            raise HTTPException(403, "Droits administrateur requis")
        row = await db.get(MaintenanceState, 1)
        if row is None:
            row = MaintenanceState(id=1, enabled=False, version=0, backup_status="none")
            db.add(row)
        if row.version != body.version:
            raise HTTPException(409, "État modifié ; actualiser")
        if row.enabled != body.enabled:
            row.enabled, row.version = body.enabled, row.version + 1
            row.backup_status = "none"
            row.backup_at = row.backup_bytes = row.backup_name = row.backup_sha256 = None
            db.add(
                Audit(
                    user_id=actor.id,
                    action="maintenance.mode",
                    target="application",
                    status="enabled" if body.enabled else "disabled",
                    ip=request.client.host if request.client else None,
                )
            )
        await db.commit()
        state.enabled = row.enabled
        return view(row)


async def finish(receipt: Receipt | None, result: str, owner: int, version: int) -> View:
    async with Session() as db:
        row = await db.get(MaintenanceState, 1)
        if not row:
            raise RuntimeError("Mode maintenance absent")
        values: dict[str, object] = {"backup_status": result, "version": version + 1}
        if receipt:
            values.update(
                backup_name=receipt.name,
                backup_bytes=receipt.size,
                backup_sha256=receipt.sha256,
                backup_at=datetime.now(UTC),
            )
        await db.execute(
            update(MaintenanceState)
            .where(
                MaintenanceState.id == 1,
                MaintenanceState.version == version,
                MaintenanceState.enabled.is_(True),
            )
            .values(**values)
        )
        db.add(Audit(user_id=owner, action="maintenance.backup", target="database", status=result))
        await db.commit()
        await db.refresh(row)
        return view(row)


@router.post("/backup", response_model=View)
async def backup(body: Confirmation, user: Admin) -> View:
    if not body.confirm:
        raise HTTPException(422, "Confirmation explicite requise")
    if not settings.maintenance_backup_directory:
        raise HTTPException(403, "Sauvegardes non configurées")
    from app.power import heavy_allowed

    if not heavy_allowed(ignore_maintenance=True):
        raise HTTPException(423, "Sauvegarde suspendue par le profil ou la température")
    if lock.locked():
        raise HTTPException(409, "Opération maintenance en cours")
    async with lock:
        async with Session() as db:
            actor = await db.get(User, user.id)
            if not actor or not actor.is_active or actor.role != "admin":
                raise HTTPException(403, "Droits administrateur requis")
            row = await db.get(MaintenanceState, 1)
            if not row or not row.enabled or row.version != body.version:
                raise HTTPException(409, "Activer/actualiser le mode maintenance")
            bind = db.get_bind()
            source = bind.engine.url.database
            if (
                bind.dialect.name != "sqlite"
                or not source
                or source == ":memory:"
                or source.startswith("file:")
            ):
                raise HTTPException(409, "Seule une base SQLite fichier est prise en charge")
            row.version += 1
            row.backup_status = "running"
            row.backup_at = row.backup_bytes = row.backup_name = row.backup_sha256 = None
            db.add(
                Audit(
                    user_id=actor.id,
                    action="maintenance.backup",
                    target="database",
                    status="requested",
                )
            )
            await db.commit()
            owner, version = actor.id, row.version
        try:
            receipt = await snapshot(
                source,
                settings.maintenance_backup_directory,
                settings.maintenance_backup_max_bytes,
                settings.maintenance_backup_max_files,
            )
        except asyncio.CancelledError:
            await asyncio.shield(finish(None, "unknown", owner, version))
            raise
        except Exception:
            # Ni chemins, ni SQL ni secrets dans les erreurs ou les logs.
            logging.getLogger(__name__).warning("maintenance_backup_failed")
            return await finish(None, "failed", owner, version)
        return await finish(receipt, "ready", owner, version)
