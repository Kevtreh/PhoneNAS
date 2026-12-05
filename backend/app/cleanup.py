"""Nettoyage borné : aperçu lié au compte, sans chemins fournis par l'API."""

import asyncio
import hashlib
import os
import re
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
    recursive: bool = False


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
class Directory:
    name: str
    device: int
    inode: int


@dataclass(frozen=True)
class Plan:
    user_id: int
    label: str
    path: str
    device: int
    inode: int
    files: tuple[Candidate, ...]
    expires: float
    directories: tuple[Directory, ...] = ()
    kind: str = "selective"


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


def selected(name: str, kind: str) -> bool:
    if kind in {"cache", "temporary"}:
        return True
    if kind == "logs":
        return bool(re.fullmatch(r".+\.log(?:\.[0-9]+)?(?:\.gz)?", name))
    return Path(name).suffix in {".tmp", ".cache", ".log"}


def safe_directory(fd: int, device: int) -> os.stat_result:
    info = os.fstat(fd)
    if (
        info.st_dev != device
        or info.st_uid != os.getuid()
        or info.st_mode & (stat.S_IWGRP | stat.S_IWOTH)
    ):
        raise ValueError("Sous-répertoire non privé ou autre système de fichiers")
    return info


def scan_tree(
    path: str, age: int, now: float, recursive: bool, kind: str
) -> tuple[int, int, tuple[Candidate, ...], tuple[Directory, ...]]:
    fd = directory_fd(path)
    try:
        root = os.fstat(fd)
        candidates: list[Candidate] = []
        directories: list[Directory] = []
        visited = total = 0

        def walk(parent: int, prefix: str, depth: int) -> None:
            nonlocal visited, total
            with os.scandir(parent) as entries:
                for entry in entries:
                    visited += 1
                    if visited > 5000:
                        raise ValueError("Arbre supérieur à 5000 entrées")
                    relative = prefix + entry.name
                    if len(relative) > 1024:
                        raise ValueError("Chemin trop long")
                    info = entry.stat(follow_symlinks=False)
                    if stat.S_ISDIR(info.st_mode) and recursive:
                        if depth >= 8 or len(directories) >= 256:
                            raise ValueError("Profondeur/quantité de dossiers dépassée")
                        child = os.open(
                            entry.name, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW, dir_fd=parent
                        )
                        try:
                            current = safe_directory(child, root.st_dev)
                            if (current.st_dev, current.st_ino) != (info.st_dev, info.st_ino):
                                raise ValueError("Dossier modifié pendant le scan")
                            directories.append(Directory(relative, current.st_dev, current.st_ino))
                            walk(child, relative + "/", depth + 1)
                        finally:
                            os.close(child)
                    elif (
                        stat.S_ISREG(info.st_mode)
                        and info.st_nlink == 1
                        and info.st_uid == os.getuid()
                        and info.st_dev == root.st_dev
                        and selected(entry.name, kind)
                        and info.st_mtime <= now - age * 3600
                    ):
                        if len(candidates) >= 1000 or total + info.st_size > 128 * 1024 * 1024:
                            raise ValueError("Aperçu supérieur à 1000 fichiers ou 128 Mio")
                        candidates.append(fingerprint(relative, info))
                        total += info.st_size

        walk(fd, "", 0)
        return (
            root.st_dev,
            root.st_ino,
            tuple(sorted(candidates, key=lambda item: item.name)),
            tuple(directories),
        )
    finally:
        os.close(fd)


def scan(path: str, age: int, now: float) -> tuple[int, int, tuple[Candidate, ...]]:
    device, inode, files, _ = scan_tree(path, age, now, False, "selective")
    return device, inode, files


def parent_fd(root: int, name: str, plan: Plan) -> tuple[int, str]:
    parts = name.split("/")
    if any(part in {"", ".", ".."} for part in parts) or name.startswith("/"):
        raise ValueError("Chemin relatif invalide")
    expected = {d.name: (d.device, d.inode) for d in plan.directories}
    fd = os.dup(root)
    prefix = ""
    try:
        for part in parts[:-1]:
            prefix += part
            child = os.open(part, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW, dir_fd=fd)
            try:
                info = safe_directory(child, plan.device)
                if expected.get(prefix) != (info.st_dev, info.st_ino):
                    raise ValueError("Parent modifié depuis l'aperçu")
            except BaseException:
                os.close(child)
                raise
            os.close(fd)
            fd = child
            prefix += "/"
        return fd, parts[-1]
    except BaseException:
        os.close(fd)
        raise


def check_file(parent: int, name: str, item: Candidate) -> None:
    info = os.stat(name, dir_fd=parent, follow_symlinks=False)
    if (
        not stat.S_ISREG(info.st_mode)
        or info.st_nlink != 1
        or info.st_uid != os.getuid()
        or fingerprint(item.name, info) != item
    ):
        raise ValueError("Fichier modifié depuis l'aperçu")


def remove(plan: Plan) -> dict[str, int | str]:
    fd = directory_fd(plan.path)
    deleted = released = 0
    try:
        root = os.fstat(fd)
        if (root.st_dev, root.st_ino) != (plan.device, plan.inode):
            raise ValueError("La racine a changé depuis l'aperçu")
        # Prévalidation globale avant le premier effet, puis juste avant chaque unlink.
        for item in plan.files:
            parent, name = parent_fd(fd, item.name, plan)
            try:
                check_file(parent, name, item)
            finally:
                os.close(parent)
        for item in plan.files:
            parent = -1
            try:
                parent, name = parent_fd(fd, item.name, plan)
                check_file(parent, name, item)
                os.unlink(name, dir_fd=parent)
                deleted += 1
                released += item.size
            except (OSError, ValueError):
                return {"status": "partial", "deleted": deleted, "bytes": released}
            finally:
                if parent >= 0:
                    os.close(parent)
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
            kind = settings.cleanup_root_types.get(body.root, "selective")
            try:
                device, inode, files, directories = await asyncio.to_thread(
                    scan_tree, path, body.min_age_hours, time.time(), body.recursive, kind
                )
            except (OSError, ValueError):
                raise HTTPException(409, "Racine indisponible ou aperçu refusé") from None
            token = secrets.token_urlsafe(48)
            key = hashlib.sha256(token.encode()).hexdigest()
            self.plans[key] = Plan(
                user_id,
                body.root,
                path,
                device,
                inode,
                files,
                time.monotonic() + 120,
                directories,
                kind,
            )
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
            if (
                settings.cleanup_roots.get(plan.label) != plan.path
                or settings.cleanup_root_types.get(plan.label, "selective") != plan.kind
            ):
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
        "types": {
            name: settings.cleanup_root_types.get(name, "selective")
            for name in settings.cleanup_roots
        },
        "enabled": settings.cleanup_enabled,
        "heavy_allowed": heavy_allowed(),
    }
