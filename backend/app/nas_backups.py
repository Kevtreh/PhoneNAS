"""Sauvegardes rsync locales explicitement configurées, rapports durables avant effets."""

import asyncio
import os
import secrets
from datetime import UTC, datetime, timedelta
from typing import Literal

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import select

from app import backup_fs, nas, nas_fs
from app.backup_config import BackupProfile
from app.core.auth import CurrentUser
from app.core.config import settings
from app.core.database import Audit, NasBackupRun, Session, User
from app.nas import Operator
from app.power import heavy_allowed
from app.scheduler import next_time

router = APIRouter(prefix="/api/v1/nas/backups", tags=["nas-backups"])
lock = asyncio.Lock()


def enabled() -> None:
    if not settings.nas_enabled or not settings.nas_backups_enabled:
        raise HTTPException(403, "Sauvegardes désactivées")


def profile_named(name: str) -> BackupProfile:
    for profile in settings.nas_backup_profiles:
        if profile.name == name:
            return profile
    raise HTTPException(404, "Profil absent")


def view(row: NasBackupRun) -> dict[str, object]:
    return {
        "id": row.id,
        "profile": row.profile,
        "operation": row.operation,
        "status": row.status,
        "started_at": row.started_at,
        "finished_at": row.finished_at,
        "bytes": row.bytes,
    }


class Command(BaseModel):
    model_config = ConfigDict(extra="forbid")
    operation: Literal["backup", "verify", "restore"] = "backup"
    snapshot: str = Field(default="", max_length=48, pattern=r"^[a-f0-9]*$")
    destination: str = Field(default="", max_length=1024)
    confirm: bool = False


async def finish(run_id: str, status: str, size: int) -> dict[str, object]:
    async with Session() as db:
        row = await db.get(NasBackupRun, run_id)
        assert row is not None
        row.status, row.bytes, row.finished_at = status, size, datetime.now(UTC)
        db.add(
            Audit(
                user_id=row.owner_id,
                action=f"nas.backup.{row.operation}",
                target=f"backup:{row.profile}",
                status=status,
            )
        )
        await db.commit()
        return view(row)


async def execute(
    name: str, command: Command, actor_id: int | None, due_key: str | None = None
) -> dict[str, object]:
    enabled()
    profile = profile_named(name)
    if not command.confirm:
        raise HTTPException(422, "Confirmation requise")
    if actor_id is not None and actor_id != profile.owner_id:
        raise HTTPException(403, "Profil réservé au propriétaire")
    if lock.locked():
        raise HTTPException(409, "Sauvegarde occupée")
    async with lock, nas.lock:
        enabled()
        if not heavy_allowed():
            raise HTTPException(423, "Travail lourd suspendu")
        async with Session() as db:
            owner = await db.get(User, profile.owner_id)
            if not owner or not owner.is_active or owner.role not in {"admin", "operator"}:
                raise HTTPException(403, "Propriétaire inactif ou droits révoqués")
            if due_key and await db.scalar(
                select(NasBackupRun.id).where(NasBackupRun.due_key == due_key)
            ):
                raise HTTPException(409, "Occurrence déjà réservée")
            snapshot = await db.get(NasBackupRun, command.snapshot) if command.snapshot else None
            if command.operation != "backup" and (
                not snapshot
                or snapshot.profile != name
                or snapshot.owner_id != owner.id
                or snapshot.operation != "backup"
                or snapshot.status != "ok"
            ):
                raise HTTPException(404, "Snapshot absent ou non validé")
            row = NasBackupRun(
                id=secrets.token_hex(24),
                profile=name,
                owner_id=owner.id,
                operation=command.operation,
                status="running",
                started_at=datetime.now(UTC),
                due_key=due_key,
                bytes=0,
            )
            db.add(row)
            db.add(
                Audit(
                    user_id=owner.id,
                    action=f"nas.backup.{command.operation}",
                    target=f"backup:{name}",
                    status="requested",
                )
            )
            await db.commit()
            run_id = row.id
        size = 0
        try:
            target = nas.root_path(profile.root)
            # Destination pré-provisionnée hors racines NAS ; snapshot partiel jamais adopté.
            with backup_fs.store(settings.nas_backup_directory) as store:
                if command.operation == "backup":
                    with os.scandir(store) as entries:
                        for index, _ in enumerate(entries):
                            if index + 1 >= settings.nas_backup_max_snapshots:
                                raise ValueError("Stockage snapshots plein")
                    with nas_fs.directory(target, owner.id, profile.path) as source:
                        before, size = backup_fs.inventory(source, profile.max_bytes)
                        os.mkdir(run_id, mode=0o700, dir_fd=store)
                        snapshot_fd = os.open(run_id, nas_fs.DIRECTORY, dir_fd=store)
                        try:
                            os.mkdir("payload", mode=0o700, dir_fd=snapshot_fd)
                            payload = os.open("payload", nas_fs.DIRECTORY, dir_fd=snapshot_fd)
                            try:
                                await backup_fs.copy(source, payload, profile.max_bytes)
                                after, copied = backup_fs.inventory(payload, profile.max_bytes)
                                stable, _ = backup_fs.inventory(source, profile.max_bytes)
                                if before != after or before != stable or size != copied:
                                    raise ValueError("Copie non intègre ou source instable")
                                backup_fs.sync_tree(payload)
                            finally:
                                os.close(payload)
                            backup_fs.write_manifest(snapshot_fd, after)
                            os.fsync(store)
                        finally:
                            os.close(snapshot_fd)
                else:
                    snapshot_fd = os.open(command.snapshot, nas_fs.DIRECTORY, dir_fd=store)
                    try:
                        expected = backup_fs.read_manifest(snapshot_fd)
                        source = os.open("payload", nas_fs.DIRECTORY, dir_fd=snapshot_fd)
                        try:
                            actual, size = backup_fs.inventory(source, profile.max_bytes)
                            if actual != expected:
                                raise ValueError("Intégrité snapshot refusée")
                            if command.operation == "restore":
                                folder, name = nas.parent(command.destination)
                                used = 0
                                for quota_root in settings.nas_roots.values():
                                    with nas_fs.directory(quota_root, owner.id) as home:
                                        used += nas_fs.usage(home)
                                quota = settings.nas_user_quotas.get(
                                    owner.id, settings.nas_default_quota_bytes
                                )
                                if used + size > quota:
                                    raise ValueError("Quota restauration")
                                with nas_fs.directory(target, owner.id, folder) as parent:
                                    # Exclusif : jamais de restauration dans une cible préexistante.
                                    os.mkdir(name, mode=0o700, dir_fd=parent)
                                    dest = os.open(name, nas_fs.DIRECTORY, dir_fd=parent)
                                    try:
                                        await backup_fs.copy(source, dest, profile.max_bytes)
                                        restored, restored_size = backup_fs.inventory(
                                            dest, profile.max_bytes
                                        )
                                        if restored != expected or restored_size != size:
                                            raise ValueError("Restauration non intègre")
                                        backup_fs.sync_tree(dest)
                                        os.fsync(parent)
                                    finally:
                                        os.close(dest)
                        finally:
                            os.close(source)
                    finally:
                        os.close(snapshot_fd)
        except asyncio.CancelledError:
            await asyncio.shield(finish(run_id, "interrupted", size))
            raise
        except (OSError, ValueError, TimeoutError):
            return await finish(run_id, "failed", size)
        return await finish(run_id, "ok", size)


async def recover() -> None:
    # Ne rejoue aucun effet après crash, aucun effacement/adoption automatique.
    async with Session() as db:
        rows = await db.scalars(select(NasBackupRun).where(NasBackupRun.status == "running"))
        for row in rows:
            row.status, row.finished_at = "interrupted", datetime.now(UTC)
        await db.commit()


async def tick(now: datetime | None = None) -> None:
    if not settings.nas_enabled or not settings.nas_backups_enabled:
        return
    current = (now or datetime.now(UTC)).replace(second=0, microsecond=0)
    for profile in settings.nas_backup_profiles:
        if (
            not profile.enabled
            or next_time(profile.cron, current - timedelta(seconds=1)) != current
        ):
            continue
        try:
            await execute(
                profile.name, Command(confirm=True), None, f"{profile.name}:{current.isoformat()}"
            )
        except HTTPException:
            continue


@router.get("")
async def profiles(user: CurrentUser) -> dict[str, object]:
    return {
        "enabled": settings.nas_enabled and settings.nas_backups_enabled,
        "profiles": [
            {
                "name": p.name,
                "root": p.root,
                "path": p.path,
                "cron": p.cron,
                "enabled": p.enabled,
                "max_bytes": p.max_bytes,
            }
            for p in settings.nas_backup_profiles
            if p.owner_id == user.id
        ],
    }


@router.get("/runs")
async def runs(user: CurrentUser) -> list[dict[str, object]]:
    async with Session() as db:
        rows = await db.scalars(
            select(NasBackupRun)
            .where(NasBackupRun.owner_id == user.id)
            .order_by(NasBackupRun.started_at.desc())
            .limit(100)
        )
        return [view(row) for row in rows]


@router.post("/{name}/run")
async def manual(name: str, command: Command, user: Operator) -> dict[str, object]:
    return await execute(name, command, user.id)
