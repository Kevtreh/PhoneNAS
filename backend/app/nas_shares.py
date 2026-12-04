"""Partage LAN explicite, jetons jamais dans un chemin HTTP, compteur avant flux."""

import asyncio
import hashlib
import json
import os
import secrets
import time
from collections import OrderedDict, deque
from collections.abc import AsyncIterator
from datetime import UTC, datetime, timedelta

from argon2.exceptions import VerificationError
from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import func, select
from starlette.background import BackgroundTask

from app import nas, nas_fs
from app.core.auth import hash_slots, hasher
from app.core.config import settings
from app.core.database import Audit, NasShare, Session, User
from app.nas import Operator, guarded, lock, parent, root_path

router = APIRouter(prefix="/api/v1/nas/shares", tags=["nas-shares"])
# Admission bornée avant Argon2 et lecture DB. Pas de conservation des jetons/mots de passe.
attempts: OrderedDict[str, deque[float]] = OrderedDict()
global_attempts: deque[float] = deque()
streams = 0


def enabled() -> None:
    if not settings.nas_enabled or not settings.nas_shares_enabled:
        raise HTTPException(403, "Partage NAS désactivé")


def utc(value: datetime) -> datetime:
    return value.replace(tzinfo=UTC) if value.tzinfo is None else value.astimezone(UTC)


def fingerprint(home: int, fd: int, target: str) -> str:
    directory, info = os.fstat(home), os.fstat(fd)
    values = [
        target,
        directory.st_dev,
        directory.st_ino,
        info.st_dev,
        info.st_ino,
        info.st_size,
        info.st_mtime_ns,
        info.st_ctime_ns,
    ]
    return hashlib.sha256(json.dumps(values).encode()).hexdigest()


def admission(request: Request) -> None:
    now = time.monotonic()
    key = request.client.host if request.client else "unknown"
    while global_attempts and now - global_attempts[0] >= 60:
        global_attempts.popleft()
    if key not in attempts and len(attempts) >= 128:
        attempts.popitem(last=False)
    bucket = attempts.setdefault(key, deque())
    while bucket and now - bucket[0] >= 60:
        bucket.popleft()
    if len(bucket) >= 5 or len(global_attempts) >= 32 or hash_slots.locked():
        raise HTTPException(429, "Trop de demandes de partage", headers={"Retry-After": "60"})
    attempts.move_to_end(key)
    bucket.append(now)
    global_attempts.append(now)


class Create(BaseModel):
    model_config = ConfigDict(extra="forbid")
    root: str = Field(max_length=32)
    path: str = Field(max_length=1024)
    expires_s: int = Field(default=3600, ge=60, le=604800)
    max_downloads: int = Field(default=1, ge=1, le=100)
    password: str | None = Field(default=None, min_length=12, max_length=128, repr=False)
    confirm: bool = False


@router.post("", status_code=201)
async def create(body: Create, user: Operator) -> dict[str, object]:
    enabled()
    if not body.confirm:
        raise HTTPException(422, "Confirmer la création du droit de lecture")
    if hash_slots.locked():
        raise HTTPException(429, "Création occupée")
    async with hash_slots:
        password_hash = (
            await asyncio.to_thread(hasher.hash, body.password) if body.password else None
        )
    target = root_path(body.root)
    async with guarded(), lock, Session() as db:
        enabled()
        now = datetime.now(UTC)
        active = select(NasShare).where(
            NasShare.revoked.is_(False),
            NasShare.expires_at > now,
            NasShare.downloads < NasShare.max_downloads,
        )
        total = await db.scalar(select(func.count()).select_from(active.subquery()))
        mine = await db.scalar(
            select(func.count()).select_from(active.where(NasShare.owner_id == user.id).subquery())
        )
        if (total or 0) >= 32 or (mine or 0) >= 8:
            raise HTTPException(409, "Maximum huit partages par compte, trente-deux globalement")
        folder, name = parent(body.path)
        with nas_fs.directory(target, user.id, folder) as home:
            fd = nas_fs.regular(home, name)
            try:
                if os.fstat(fd).st_size > 67108864:
                    raise HTTPException(413, "Partage limité à 64 Mio")
                digest = fingerprint(home, fd, target)
            finally:
                os.close(fd)
        await nas.audit(user, "nas.share.create", body.root, "requested")
        token = secrets.token_urlsafe(32)
        row = NasShare(
            id=secrets.token_hex(24),
            owner_id=user.id,
            root=body.root,
            path=body.path,
            token_hash=hashlib.sha256(token.encode()).hexdigest(),
            password_hash=password_hash,
            fingerprint=digest,
            created_at=now,
            expires_at=now + timedelta(seconds=body.expires_s),
            max_downloads=body.max_downloads,
            downloads=0,
            revoked=False,
        )
        db.add(row)
        await db.commit()
        return {
            "id": row.id,
            "fragment": token,
            "expires_at": row.expires_at,
            "max_downloads": row.max_downloads,
        }


@router.get("")
async def listing(user: Operator) -> dict[str, object]:
    async with Session() as db:
        rows = await db.scalars(
            select(NasShare)
            .where(NasShare.owner_id == user.id)
            .order_by(NasShare.created_at.desc())
            .limit(100)
        )
        return {
            "enabled": settings.nas_enabled and settings.nas_shares_enabled,
            "items": [
                {
                    "id": row.id,
                    "root": row.root,
                    "path": row.path,
                    "expires_at": row.expires_at,
                    "revoked": row.revoked,
                    "downloads": row.downloads,
                    "max_downloads": row.max_downloads,
                    "password_protected": row.password_hash is not None,
                }
                for row in rows
            ],
        }


@router.delete("/{share_id}")
async def revoke(share_id: str, user: Operator) -> dict[str, str]:
    # Révocation permise même si les opt-ins sont désactivés.
    async with lock, Session() as db:
        row = await db.get(NasShare, share_id)
        if not row or row.owner_id != user.id:
            raise HTTPException(404, "Partage absent")
        await nas.audit(user, "nas.share.revoke", row.root, "requested")
        row.revoked = True
        await db.commit()
        return {"status": "revoked"}


class Access(BaseModel):
    model_config = ConfigDict(extra="forbid")
    token: str = Field(min_length=43, max_length=43, pattern=r"^[A-Za-z0-9_-]+$", repr=False)
    password: str = Field(default="", max_length=128, repr=False)


@router.post("/download")
async def download(body: Access, request: Request) -> StreamingResponse:
    global streams
    enabled()
    admission(request)
    # Quatre flux maximum ; aucun droit d'accès ne dépend de ce compteur en RAM.
    if streams >= 4:
        raise HTTPException(429, "Flux de partage occupés")
    streams += 1
    fd: int | None = None
    try:
        async with guarded(), hash_slots, lock, Session() as db:
            row = await db.scalar(
                select(NasShare).where(
                    NasShare.token_hash == hashlib.sha256(body.token.encode()).hexdigest()
                )
            )
            owner = await db.get(User, row.owner_id) if row else None
            if (
                not row
                or not owner
                or not owner.is_active
                or owner.role not in {"admin", "operator"}
                or row.revoked
                or utc(row.expires_at) <= datetime.now(UTC)
                or row.downloads >= row.max_downloads
            ):
                raise HTTPException(404, "Partage indisponible")
            if row.password_hash:
                accepted: bool
                try:
                    accepted = await asyncio.to_thread(
                        hasher.verify, row.password_hash, body.password
                    )
                except VerificationError:
                    accepted = False
                if not accepted:
                    raise HTTPException(404, "Partage indisponible")
            enabled()
            await db.refresh(owner)
            if (
                not owner.is_active
                or owner.role not in {"admin", "operator"}
                or utc(row.expires_at) <= datetime.now(UTC)
            ):
                raise HTTPException(404, "Partage indisponible")
            target = root_path(row.root)
            folder, name = parent(row.path)
            with nas_fs.directory(target, owner.id, folder) as home:
                fd = nas_fs.regular(home, name)
                if fingerprint(home, fd, target) != row.fingerprint:
                    raise HTTPException(404, "Partage indisponible")
            size = os.fstat(fd).st_size
            # Réserver AVANT le premier octet : interruption compte comme tentative consommée.
            row.downloads += 1
            db.add(
                Audit(
                    user_id=owner.id,
                    action="nas.share.download",
                    target=f"share:{row.id}",
                    status="requested",
                )
            )
            await db.commit()
    except BaseException:
        if fd is not None:
            os.close(fd)
        streams -= 1
        raise
    assert fd is not None
    opened = fd
    released = False

    def release() -> None:
        nonlocal released
        global streams
        if not released:
            released = True
            os.close(opened)
            streams -= 1

    async def stream() -> AsyncIterator[bytes]:
        try:
            position = 0
            while position < size:
                block = os.pread(opened, min(65536, size - position), position)
                if not block:
                    break
                position += len(block)
                yield block
                await asyncio.sleep(0)
        finally:
            release()

    return StreamingResponse(
        stream(),
        media_type="application/octet-stream",
        background=BackgroundTask(release),
        headers={
            "Content-Length": str(size),
            "Content-Disposition": 'attachment; filename="shared-file.bin"',
            "X-Content-Type-Options": "nosniff",
            "Cache-Control": "no-store",
            "Referrer-Policy": "no-referrer",
        },
    )
