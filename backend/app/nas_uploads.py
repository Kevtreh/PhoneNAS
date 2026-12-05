"""Transferts NAS durables : fsync avant offset, publication atomique sans écrasement."""

import asyncio
import hashlib
import os
import secrets
import stat
from collections.abc import Iterator
from contextlib import contextmanager
from datetime import UTC, datetime, timedelta

from fastapi import APIRouter, HTTPException, Query, Request
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app import nas, nas_fs
from app.core.config import settings
from app.core.database import NasUpload, Session, User
from app.nas import Operator, Upload, guarded, lock, parent, root_path
from app.power import heavy_allowed

router = APIRouter(prefix="/api/v1/nas/uploads", tags=["nas-uploads"])
slots = asyncio.Semaphore(2)
ACTIVE = ("creating", "active", "publishing", "cancelling")


def utc(value: datetime) -> datetime:
    return value.replace(tzinfo=UTC) if value.tzinfo is None else value.astimezone(UTC)


def temp(row: NasUpload) -> str:
    # ID généré uniquement par le serveur, aucune entrée de nom interne libre.
    return ".upload-" + row.id


def identity(home: int, target: str) -> str:
    info = os.fstat(home)
    return hashlib.sha256(f"{target}\0{info.st_dev}\0{info.st_ino}".encode()).hexdigest()


@contextmanager
def space(row: NasUpload) -> Iterator[int]:
    target = root_path(row.root)
    with nas_fs.directory(target, row.owner_id) as home:
        if identity(home, target) != row.fingerprint:
            raise ValueError("Racine ou espace remplacé")
        yield home


def checked(home: int, row: NasUpload, *, writable: bool = False) -> int:
    fd = os.open(
        temp(row),
        (os.O_RDWR if writable else os.O_RDONLY) | os.O_NOFOLLOW | os.O_NONBLOCK | os.O_CLOEXEC,
        dir_fd=home,
    )
    info = os.fstat(fd)
    if (
        not stat.S_ISREG(info.st_mode)
        or info.st_nlink != 1
        or info.st_uid != os.getuid()
        or str(info.st_dev) != row.device
        or str(info.st_ino) != row.inode
        or not row.offset <= info.st_size <= row.size
    ):
        os.close(fd)
        raise ValueError("Temporaire changé")
    return fd


async def owned(db: AsyncSession, token: str, user: User, *, expired: bool = False) -> NasUpload:
    row = await db.get(NasUpload, token)
    if not row or row.owner_id != user.id:
        raise HTTPException(404, "Transfert absent")
    root_path(row.root)
    if not expired and datetime.now(UTC) > utc(row.expires_at):
        raise HTTPException(410, "Transfert expiré ; annulation explicite nécessaire")
    return row


def view(row: NasUpload) -> dict[str, object]:
    return {
        "id": row.id,
        "root": row.root,
        "path": row.path,
        "size": row.size,
        "offset": row.offset,
        "status": row.status,
        "expires_at": row.expires_at,
    }


def quota(user_id: int, reserve: int = 0) -> None:
    used = 0
    for target in settings.nas_roots.values():
        with nas_fs.directory(target, user_id) as home:
            used += nas_fs.usage(home)
    if used + reserve > settings.nas_user_quotas.get(user_id, settings.nas_default_quota_bytes):
        raise HTTPException(413, "Quota dépassé")


@router.get("")
async def listing(user: Operator) -> list[dict[str, object]]:
    if not settings.nas_enabled:
        raise HTTPException(403, "NAS désactivé")
    async with Session() as db:
        rows = await db.scalars(
            select(NasUpload)
            .where(NasUpload.owner_id == user.id, NasUpload.status.in_(ACTIVE))
            .order_by(NasUpload.created_at.desc())
            .limit(8)
        )
        return [view(row) for row in rows]


@router.post("", status_code=201)
async def begin(body: Upload, user: Operator) -> dict[str, object]:
    target = root_path(body.root)
    if not heavy_allowed():
        raise HTTPException(423, "Transferts lourds suspendus")
    async with guarded(), lock, Session() as db:
        parent(body.path)
        if body.size > settings.nas_upload_max_bytes:
            raise HTTPException(413, "Taille maximale dépassée")
        count = await db.scalar(
            select(func.count()).select_from(NasUpload).where(NasUpload.status.in_(ACTIVE))
        )
        mine = await db.scalar(
            select(NasUpload.id)
            .where(NasUpload.owner_id == user.id, NasUpload.status.in_(ACTIVE))
            .limit(1)
        )
        if mine or (count is not None and count >= 8):
            raise HTTPException(
                409, "Un transfert par compte, huit maximum ; inspecter les réservations"
            )
        quota(user.id, body.size)
        await nas.audit(user, "nas.upload", body.root, "requested")
        with nas_fs.directory(target, user.id) as home:
            now = datetime.now(UTC)
            row = NasUpload(
                id=secrets.token_hex(24),
                owner_id=user.id,
                root=body.root,
                path=body.path,
                size=body.size,
                offset=0,
                status="creating",
                fingerprint=identity(home, target),
                created_at=now,
                expires_at=now + timedelta(hours=24),
            )
            db.add(row)
            await db.commit()  # intention avant création du temporaire
            fd = os.open(
                temp(row),
                os.O_RDWR | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW | os.O_CLOEXEC,
                0o600,
                dir_fd=home,
            )
            try:
                info = os.fstat(fd)
                os.fsync(fd)
                os.fsync(home)
                row.device, row.inode, row.status = str(info.st_dev), str(info.st_ino), "active"
                await db.commit()
            finally:
                os.close(fd)
        return view(row)


@router.get("/{token}")
async def state(token: str, user: Operator) -> dict[str, object]:
    async with guarded(), lock, Session() as db:
        row = await owned(db, token, user)
        if row.status == "active":
            with space(row) as home:
                fd = checked(home, row)
                os.close(fd)
        return view(row)


@router.patch("/{token}")
async def chunk(
    token: str, user: Operator, request: Request, offset: int = Query(ge=0)
) -> dict[str, int]:
    if not heavy_allowed():
        raise HTTPException(423, "Transferts lourds suspendus")
    if slots.locked():
        raise HTTPException(429, "Deux blocs simultanés maximum")
    # Le slot couvre aussi l'attente du verrou/commit, pas seulement la réception.
    async with slots:
        async with Session() as db:
            await owned(db, token, user)
        data = bytearray()
        try:
            async with asyncio.timeout(10):
                async for block in request.stream():
                    if len(data) + len(block) > 1048576:
                        raise HTTPException(413, "Bloc maximum 1 Mio")
                    data.extend(block)
        except TimeoutError:
            raise HTTPException(408, "Transfert trop lent") from None
        async with guarded(), lock, Session() as db:
            row = await owned(db, token, user)
            if not heavy_allowed():
                raise HTTPException(423, "Transferts lourds suspendus")
            if row.status != "active" or row.offset != offset:
                raise HTTPException(409, "Relire état/offset serveur avant reprise")
            if offset + len(data) > row.size:
                raise HTTPException(413, "Taille déclarée dépassée")
            with space(row) as home:
                fd = checked(home, row, writable=True)
                try:
                    # Le fichier contient parfois une queue fsyncée non acquittée après crash.
                    # Réserver encore le reste déclaré, sans compter deux fois cette queue.
                    reserve = row.size - os.fstat(fd).st_size
                    quota(user.id, reserve)
                    await nas.audit(user, "nas.upload", row.root, "requested")
                    written = os.pwrite(fd, data, offset)
                    os.fsync(fd)
                    row.offset += written
                    await db.commit()  # seul cet offset durable est communiqué au client
                finally:
                    os.close(fd)
            return {"offset": row.offset}


@router.post("/{token}/complete")
async def complete(token: str, user: Operator) -> dict[str, str]:
    async with guarded(), lock, Session() as db:
        if not heavy_allowed():
            raise HTTPException(423, "Transferts lourds suspendus")
        row = await owned(db, token, user)
        if row.status == "completed":
            return {"status": "ok"}
        if row.status != "active" or row.offset != row.size:
            raise HTTPException(409, "Transfert incomplet ou publication à inspecter")
        folder, name = parent(row.path)
        with space(row) as home, nas_fs.directory(root_path(row.root), user.id, folder) as dst:
            fd = checked(home, row)
            os.close(fd)
            quota(user.id)
            await nas.audit(user, "nas.upload", row.root, "requested")
            row.status = "publishing"
            await db.commit()
            try:
                nas_fs.rename_no_replace(home, temp(row), dst, name, internal=True)
            except FileExistsError:
                row.status = "active"
                await db.commit()
                raise HTTPException(409, "Destination occupée ; aucun remplacement") from None
            os.fsync(dst)
            os.fsync(home)
            row.status = "completed"
            await db.commit()
        await nas.audit(user, "nas.upload", row.root, "ok")
        return {"status": "ok"}


@router.delete("/{token}")
async def cancel(token: str, user: Operator) -> dict[str, str]:
    async with guarded(), lock, Session() as db:
        row = await owned(db, token, user, expired=True)
        if row.status == "cancelled":
            return {"status": "ok"}
        if row.status not in {"active", "creating"}:
            raise HTTPException(409, "Réconcilier la publication/annulation avant nouvel essai")
        await nas.audit(user, "nas.upload.cancel", row.root, "requested")
        with space(row) as home:
            # creating sans empreinte inode : ne pas supprimer un objet non identifié.
            try:
                fd = checked(home, row)
            except FileNotFoundError:
                if row.status != "creating":
                    raise
            else:
                os.close(fd)
                row.status = "cancelling"
                await db.commit()
                os.unlink(temp(row), dir_fd=home)
                os.fsync(home)
        row.status = "cancelled"
        await db.commit()
        await nas.audit(user, "nas.upload.cancel", row.root, "ok")
        return {"status": "ok"}


class Confirm(BaseModel):
    model_config = ConfigDict(extra="forbid")
    confirm: bool = False


@router.post("/{token}/reconcile")
async def reconcile(token: str, body: Confirm, user: Operator) -> dict[str, object]:
    """Lecture identités seulement ; aucun retry de rename/unlink après crash."""
    if not body.confirm:
        raise HTTPException(422, "Confirmation requise")
    async with guarded(), lock, Session() as db:
        row = await owned(db, token, user, expired=True)
        if row.status not in {"creating", "publishing", "cancelling"}:
            raise HTTPException(409, "État non réconciliable automatiquement")
        await nas.audit(user, "nas.upload.reconcile", row.root, "requested")
        with space(row) as home:
            if row.status == "creating":
                try:
                    fd = os.open(
                        temp(row), os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK, dir_fd=home
                    )
                except FileNotFoundError:
                    row.status = "cancelled"
                else:
                    try:
                        info = os.fstat(fd)
                        if (
                            not stat.S_ISREG(info.st_mode)
                            or info.st_nlink != 1
                            or info.st_uid != os.getuid()
                            or info.st_mode & 0o077
                            or info.st_dev != os.fstat(home).st_dev
                            or info.st_size != 0
                        ):
                            raise ValueError("Objet sans identité non adoptable")
                        os.fsync(fd)
                        os.fsync(home)
                        row.device, row.inode = str(info.st_dev), str(info.st_ino)
                        row.status = "active"
                    finally:
                        os.close(fd)
                await db.commit()
                await nas.audit(user, "nas.upload.reconcile", row.root, "ok")
                return view(row)
            try:
                fd = checked(home, row)
            except FileNotFoundError:
                if row.status == "cancelling":
                    row.status = "cancelled"
                else:
                    folder, name = parent(row.path)
                    with nas_fs.directory(root_path(row.root), user.id, folder) as dst:
                        fd = nas_fs.regular(dst, name)
                        try:
                            info = os.fstat(fd)
                            if (str(info.st_dev), str(info.st_ino), info.st_size) != (
                                row.device,
                                row.inode,
                                row.size,
                            ):
                                raise ValueError("Destination non reconnue")
                        finally:
                            os.close(fd)
                    row.status = "completed"
            else:
                os.close(fd)
                row.status = "active"  # l'effet n'a pas eu lieu, aucune répétition ici
        await db.commit()
        await nas.audit(user, "nas.upload.reconcile", row.root, "ok")
        return view(row)


class Prefix(BaseModel):
    model_config = ConfigDict(extra="forbid")
    offset: int = Field(ge=0, le=1073741824)
    sha256: str = Field(min_length=64, max_length=64, pattern=r"^[a-f0-9]{64}$", repr=False)


@router.post("/{token}/verify")
async def verify(token: str, body: Prefix, user: Operator) -> dict[str, bool]:
    """Vérifier le fichier choisi localement avant de reprendre, sans exposer le hash serveur."""
    import time

    if not heavy_allowed():
        raise HTTPException(423, "Vérification lourde suspendue")
    async with guarded(), lock, Session() as db:
        row = await owned(db, token, user)
        if row.status != "active" or row.offset != body.offset:
            raise HTTPException(409, "Offset ou état modifié")
        # Lecture bornée et contrôles d'identité, aucun chemin/temporaire fourni par le client.
        with space(row) as home:
            fd = checked(home, row)
            try:
                digest = hashlib.sha256()
                position = 0
                deadline = time.monotonic() + 3
                while position < row.offset:
                    if time.monotonic() > deadline:
                        raise HTTPException(503, "Vérification trop lente ; conserver le transfert")
                    block = os.pread(fd, min(65536, row.offset - position), position)
                    if not block:
                        raise ValueError("Fichier tronqué")
                    digest.update(block)
                    position += len(block)
            finally:
                os.close(fd)
        import hmac

        if not hmac.compare_digest(digest.hexdigest(), body.sha256):
            raise HTTPException(409, "Le fichier sélectionné ne correspond pas au préfixe reçu")
        return {"matches": True}
