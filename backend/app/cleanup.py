"""Nettoyage borné : aperçu lié au compte, sans chemins fournis par l'API."""

import asyncio
import hashlib
import os
import secrets
import stat
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, ConfigDict, Field

from app.core.config import settings
from app.core.database import Audit, Session, User
from app.power import heavy_allowed
from app.service_actions import operator

router = APIRouter(prefix="/api/v1/maintenance/cleanup", tags=["maintenance"])
Operator = Annotated[User, Depends(operator)]


class PreviewRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    root: str = Field(pattern=r"^[a-zA-Z0-9-]{1,32}$")
    min_age_hours: int = Field(default=24, ge=1, le=8760)


class ExecuteRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    token: str = Field(min_length=40, max_length=128, repr=False)
    confirm: bool


@dataclass(frozen=True)
class Candidate:
    name: str
    device: int
    inode: int
    size: int
    modified: int
    changed: int


@dataclass(frozen=True)
class Plan:
    user_id: int
    label: str
    path: str
    device: int
    inode: int
    files: tuple[Candidate, ...]
    expires: float


def directory_fd(path: str) -> int:
    """Walk openat/O_NOFOLLOW de tous les parents, pas seulement du dernier."""
    target = Path(path)
    if (
        not target.is_absolute()
        or ".." in target.parts
        or target == Path("/")
        or target == Path.home()
    ):
        raise ValueError("Une racine de nettoyage dédiée absolue est requise")
    fd = os.open("/", os.O_RDONLY | os.O_DIRECTORY)
    try:
        for part in target.parts[1:]:
            child = os.open(part, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW, dir_fd=fd)
            os.close(fd)
            fd = child
        info = os.fstat(fd)
        if info.st_uid != os.getuid() or info.st_mode & (stat.S_IWGRP | stat.S_IWOTH):
            raise ValueError("Racine non privée ou non possédée par ce compte")
        return fd
    except BaseException:
        os.close(fd)
        raise


def fingerprint(name: str, info: os.stat_result) -> Candidate:
    return Candidate(
        name, info.st_dev, info.st_ino, info.st_size, info.st_mtime_ns, info.st_ctime_ns
    )


def scan(path: str, age: int, now: float) -> tuple[int, int, tuple[Candidate, ...]]:
    fd = directory_fd(path)
    try:
        root = os.fstat(fd)
        candidates: list[Candidate] = []
        total = 0
        with os.scandir(fd) as entries:
            for index, entry in enumerate(entries):
                if index >= 5000:
                    raise ValueError("Répertoire trop grand pour un aperçu borné")
                info = entry.stat(follow_symlinks=False)
                if (
                    not stat.S_ISREG(info.st_mode)
                    or info.st_nlink != 1
                    or Path(entry.name).suffix not in {".tmp", ".cache", ".log"}
                    or info.st_mtime > now - age * 3600
                ):
                    continue
                if len(candidates) >= 1000 or total + info.st_size > 128 * 1024 * 1024:
                    raise ValueError("Aperçu supérieur à 1000 fichiers ou 128 Mio")
                candidates.append(fingerprint(entry.name, info))
                total += info.st_size
        return root.st_dev, root.st_ino, tuple(sorted(candidates, key=lambda item: item.name))
    finally:
        os.close(fd)


def remove(plan: Plan) -> dict[str, int | str]:
    fd = directory_fd(plan.path)
    deleted = released = 0
    try:
        root = os.fstat(fd)
        if (root.st_dev, root.st_ino) != (plan.device, plan.inode):
            raise ValueError("La racine a changé depuis l'aperçu")
        # Refus global avant la première suppression si l'un des candidats a changé.
        for item in plan.files:
            info = os.stat(item.name, dir_fd=fd, follow_symlinks=False)
            if (
                not stat.S_ISREG(info.st_mode)
                or info.st_nlink != 1
                or fingerprint(item.name, info) != item
            ):
                raise ValueError("Un fichier a changé ; refaire l'aperçu")
        for item in plan.files:
            try:
                info = os.stat(item.name, dir_fd=fd, follow_symlinks=False)
                if not stat.S_ISREG(info.st_mode) or fingerprint(item.name, info) != item:
                    return {"status": "partial", "deleted": deleted, "bytes": released}
                # unlink relatif : ne suit jamais un lien symbolique vers l'extérieur.
                os.unlink(item.name, dir_fd=fd)
                deleted += 1
                released += item.size
            except OSError:
                return {"status": "partial", "deleted": deleted, "bytes": released}
        return {"status": "ok", "deleted": deleted, "bytes": released}
    finally:
        os.close(fd)


class Cleanup:
    def __init__(self) -> None:
        self.plans: dict[str, Plan] = {}
        self.lock = asyncio.Lock()

    async def preview(self, user_id: int, body: PreviewRequest) -> dict[str, object]:
        async with self.lock:
            now = time.monotonic()
            self.plans = {k: v for k, v in self.plans.items() if v.expires > now}
            if len(self.plans) >= 32:
                raise HTTPException(429, "Trop d'aperçus actifs ; attendre deux minutes")
            path = settings.cleanup_roots.get(body.root)
            if path is None:
                raise HTTPException(404, "Racine non autorisée")
            try:
                device, inode, files = await asyncio.to_thread(
                    scan, path, body.min_age_hours, time.time()
                )
            except (OSError, ValueError):
                raise HTTPException(409, "Racine indisponible ou aperçu refusé") from None
            token = secrets.token_urlsafe(48)
            key = hashlib.sha256(token.encode()).hexdigest()
            self.plans[key] = Plan(user_id, body.root, path, device, inode, files, now + 120)
            return {
                "token": token,
                "expires_in_s": 120,
                "files": [{"name": f.name, "bytes": f.size} for f in files],
                "bytes": sum(f.size for f in files),
                "warning": "Suppression définitive, sans restauration",
            }

    async def execute(
        self, user: User, body: ExecuteRequest, ip: str | None
    ) -> dict[str, int | str]:
        if not settings.cleanup_enabled:
            raise HTTPException(403, "Nettoyage désactivé")
        if not heavy_allowed():
            raise HTTPException(423, "Tâches lourdes suspendues par le profil ou la température")
        if not body.confirm:
            raise HTTPException(422, "Confirmation explicite requise")
        async with self.lock:
            key = hashlib.sha256(body.token.encode()).hexdigest()
            plan = self.plans.get(key)
            if not plan or plan.user_id != user.id or plan.expires <= time.monotonic():
                raise HTTPException(409, "Aperçu expiré ou non autorisé")
            if settings.cleanup_roots.get(plan.label) != plan.path:
                raise HTTPException(409, "Configuration modifiée ; refaire l'aperçu")
            async with Session() as db:
                actor = await db.get(User, user.id)
                if not actor or not actor.is_active or actor.role not in {"operator", "admin"}:
                    raise HTTPException(403, "Droits opérateur requis")
                db.add(
                    Audit(
                        user_id=user.id,
                        action="cleanup.execute",
                        target=f"cleanup:{plan.label}",
                        status="requested",
                        ip=ip,
                    )
                )
                await db.commit()
            # Usage unique avant l'effet externe. Un résultat incertain n'autorise aucun replay.
            self.plans.pop(key)
            try:
                # Pas de to_thread ici : l'annulation de la requête ne doit pas lâcher le
                # verrou pendant qu'un thread continue de supprimer. Travail local borné.
                result = remove(plan)
            except (OSError, ValueError):
                result = {"status": "failed", "deleted": 0, "bytes": 0}
            async with Session() as db:
                db.add(
                    Audit(
                        user_id=user.id,
                        action="cleanup.execute",
                        target=f"cleanup:{plan.label}",
                        status=str(result["status"]),
                        ip=ip,
                    )
                )
                await db.commit()
            return result


cleanup = Cleanup()


@router.post("/preview")
async def preview(body: PreviewRequest, user: Operator) -> dict[str, object]:
    return await cleanup.preview(user.id, body)


@router.post("/execute")
async def execute(body: ExecuteRequest, user: Operator, request: Request) -> dict[str, int | str]:
    return await cleanup.execute(user, body, request.client.host if request.client else None)


@router.get("/roots")
async def roots(user: Operator) -> dict[str, object]:
    return {
        "items": sorted(settings.cleanup_roots),
        "enabled": settings.cleanup_enabled,
        "heavy_allowed": heavy_allowed(),
    }
