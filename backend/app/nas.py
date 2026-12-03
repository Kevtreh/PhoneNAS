"""NAS privé off par défaut ; mutations auditées, corbeille à rétention explicite."""

import asyncio
import os
import re
import secrets
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from datetime import UTC, datetime, timedelta
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import select

from app import nas_fs
from app.core.auth import CurrentUser
from app.core.config import settings
from app.core.database import Audit, NasTrash, Session, User
from app.power import heavy_allowed
from app.service_actions import operator

router = APIRouter(prefix="/api/v1/nas", tags=["nas"])
Operator = Annotated[User, Depends(operator)]
lock = asyncio.Lock()
chunk_slots = asyncio.Semaphore(2)


def root_path(root: str) -> str:
    if not settings.nas_enabled:
        raise HTTPException(403, "NAS désactivé")
    if not re.fullmatch(r"[a-z][a-z0-9-]{0,31}", root) or root not in settings.nas_roots:
        raise HTTPException(404, "Racine absente")
    return settings.nas_roots[root]


@asynccontextmanager
async def guarded() -> AsyncIterator[None]:
    try:
        yield
    except (OSError, ValueError, UnicodeError):
        raise HTTPException(409, "Chemin, quota ou stockage indisponible") from None


async def audit(user: User, action: str, root: str, status: str) -> None:
    async with Session() as db:
        current = await db.get(User, user.id)
        if (
            not current
            or not current.is_active
            or (action != "nas.download" and current.role not in {"admin", "operator"})
        ):
            raise HTTPException(403, "Droits révoqués")
        db.add(Audit(user_id=user.id, action=action, target=f"nas:{root}", status=status))
        await db.commit()


@router.get("/roots")
async def roots(user: CurrentUser) -> dict[str, object]:
    return {
        "enabled": settings.nas_enabled,
        "items": sorted(k for k in settings.nas_roots if re.fullmatch(r"[a-z][a-z0-9-]{0,31}", k))
        if settings.nas_enabled
        else [],
        "quota_bytes": settings.nas_user_quotas.get(user.id, settings.nas_default_quota_bytes),
        "upload_max_bytes": settings.nas_upload_max_bytes,
    }


@router.get("/entries")
async def entries(
    user: CurrentUser, root: str, path: str = Query("", max_length=1024)
) -> dict[str, object]:
    target = root_path(root)
    async with guarded(), lock:
        items = await asyncio.to_thread(nas_fs.listing, target, user.id, path)
        return {"items": items, "path": path}


class Folder(BaseModel):
    model_config = ConfigDict(extra="forbid")
    root: str = Field(max_length=32)
    path: str = Field(max_length=1024)


class Move(Folder):
    destination: str = Field(max_length=1024)


def parent(path: str) -> tuple[str, str]:
    components = nas_fs.parts(path)
    if not components:
        raise ValueError("Racine non mutable")
    return "/".join(components[:-1]), components[-1]


@router.post("/folders", status_code=201)
async def mkdir(body: Folder, user: Operator) -> dict[str, str]:
    target = root_path(body.root)
    async with guarded(), lock:
        folder, name = parent(body.path)
        await audit(user, "nas.mkdir", body.root, "requested")
        with nas_fs.directory(target, user.id, folder) as fd:
            os.mkdir(name, mode=0o700, dir_fd=fd)
        await audit(user, "nas.mkdir", body.root, "ok")
    return {"status": "ok"}


@router.post("/move")
async def move(body: Move, user: Operator) -> dict[str, str]:
    target = root_path(body.root)
    async with guarded(), lock:
        source, name = parent(body.path)
        dest, new_name = parent(body.destination)
        await audit(user, "nas.move", body.root, "requested")
        with (
            nas_fs.directory(target, user.id, source) as src,
            nas_fs.directory(target, user.id, dest) as dst,
        ):
            nas_fs.deletable(src, name)
            # Le noyau refuse atomiquement l'écrasement, même pour un dossier vide.
            nas_fs.rename_no_replace(src, name, dst, new_name)
        await audit(user, "nas.move", body.root, "ok")
    return {"status": "ok"}


class Upload(Folder):
    size: int = Field(ge=0, le=1073741824)


# Sessions en RAM, objets temporaires privés ; reboot = reprise non garantie.
class Pending:
    def __init__(self, owner: int, root: str, path: str, size: int, fd: int, temp: str) -> None:
        self.owner, self.root, self.path, self.size = owner, root, path, size
        self.fd, self.temp, self.offset = fd, temp, 0
        self.created = datetime.now(UTC)


pending: dict[str, Pending] = {}


@router.post("/uploads", status_code=201)
async def begin(body: Upload, user: Operator) -> dict[str, object]:
    target = root_path(body.root)
    if not heavy_allowed():
        raise HTTPException(423, "Transferts lourds suspendus")
    async with guarded(), lock:
        nas_fs.parts(body.path)
        if not body.path or body.size > settings.nas_upload_max_bytes or len(pending) >= 8:
            raise HTTPException(409, "Limite de transfert")
        if any(p.owner == user.id for p in pending.values()):
            raise HTTPException(409, "Un transfert actif par compte")
        await audit(user, "nas.upload", body.root, "requested")
        with nas_fs.directory(target, user.id) as home:
            used = 0
            for configured in settings.nas_roots.values():
                with nas_fs.directory(configured, user.id) as space:
                    used += nas_fs.usage(space)
            if used + body.size > settings.nas_user_quotas.get(
                user.id, settings.nas_default_quota_bytes
            ):
                raise HTTPException(413, "Quota dépassé")
            temp = ".upload-" + secrets.token_hex(16)
            fd = os.open(
                temp,
                os.O_RDWR | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW | os.O_CLOEXEC,
                0o600,
                dir_fd=home,
            )
        token = secrets.token_urlsafe(32)
        pending[token] = Pending(user.id, body.root, body.path, body.size, fd, temp)
        return {"id": token, "offset": 0, "size": body.size}


def owned(token: str, user: User) -> Pending:
    row = pending.get(token)
    if not row or row.owner != user.id:
        raise HTTPException(404, "Transfert absent")
    root_path(row.root)
    if (datetime.now(UTC) - row.created).total_seconds() > 3600:
        raise HTTPException(410, "Transfert expiré ; annuler pour libérer la réservation")
    return row


@router.get("/uploads/{token}")
async def upload_state(token: str, user: Operator) -> dict[str, int]:
    row = owned(token, user)
    return {"offset": row.offset, "size": row.size}


@router.patch("/uploads/{token}")
async def chunk(
    token: str, user: Operator, request: Request, offset: int = Query(ge=0)
) -> dict[str, int]:
    # Borner avant de prendre le verrou pour ne pas bloquer les autres requêtes sur un client lent.
    if not heavy_allowed():
        raise HTTPException(423, "Transferts lourds suspendus")
    if chunk_slots.locked():
        raise HTTPException(429, "Deux blocs simultanés maximum")
    owned(token, user)
    data = bytearray()
    await chunk_slots.acquire()
    try:
        async with asyncio.timeout(10):
            async for block in request.stream():
                if len(data) + len(block) > 1048576:
                    raise HTTPException(413, "Bloc maximum 1 Mio")
                data.extend(block)
    except TimeoutError:
        raise HTTPException(408, "Transfert trop lent") from None
    finally:
        chunk_slots.release()
    async with guarded(), lock:
        row = owned(token, user)
        if offset != row.offset:
            raise HTTPException(409, "Relire offset serveur avant reprise")
        if offset + len(data) > row.size:
            raise HTTPException(413, "Taille déclarée dépassée")
        await audit(user, "nas.upload", row.root, "requested")
        # pwrite peut écrire moins que demandé ; l'offset connu reste la seule preuve.
        written = os.pwrite(row.fd, data, offset)
        row.offset += written
        return {"offset": row.offset}


@router.post("/uploads/{token}/complete")
async def complete(token: str, user: Operator) -> dict[str, str]:
    async with guarded(), lock:
        if not heavy_allowed():
            raise HTTPException(423, "Transferts lourds suspendus")
        row = owned(token, user)
        if row.offset != row.size:
            raise HTTPException(409, "Transfert incomplet")
        folder, name = parent(row.path)
        target = root_path(row.root)
        await audit(user, "nas.upload", row.root, "requested")
        with (
            nas_fs.directory(target, user.id) as home,
            nas_fs.directory(target, user.id, folder) as dst,
        ):
            info = os.stat(row.temp, dir_fd=home, follow_symlinks=False)
            current = os.fstat(row.fd)
            if (info.st_dev, info.st_ino, info.st_size, info.st_nlink) != (
                current.st_dev,
                current.st_ino,
                row.size,
                1,
            ):
                raise ValueError("Temporaire modifié")
            os.fsync(row.fd)
            os.link(row.temp, name, src_dir_fd=home, dst_dir_fd=dst, follow_symlinks=False)
            os.unlink(row.temp, dir_fd=home)
        os.close(row.fd)
        del pending[token]
        await audit(user, "nas.upload", row.root, "ok")
        return {"status": "ok"}


@router.delete("/uploads/{token}")
async def cancel(token: str, user: Operator) -> dict[str, str]:
    async with guarded(), lock:
        row = pending.get(token)
        if not row or row.owner != user.id:
            raise HTTPException(404, "Transfert absent")
        target = root_path(row.root)
        await audit(user, "nas.upload.cancel", row.root, "requested")
        with nas_fs.directory(target, user.id) as home:
            os.unlink(row.temp, dir_fd=home)
        os.close(row.fd)
        del pending[token]
        return {"status": "ok"}


@router.get("/download")
async def download(
    user: CurrentUser, request: Request, root: str, path: str = Query(max_length=1024)
) -> StreamingResponse:
    target = root_path(root)
    async with guarded():
        folder, name = parent(path)
        with nas_fs.directory(target, user.id, folder) as home:
            fd = nas_fs.regular(home, name)
        try:
            size = os.fstat(fd).st_size
            start, end, status = 0, size - 1, 200
            raw = request.headers.get("range")
            if raw:
                match = re.fullmatch(r"bytes=([0-9]{1,20})-([0-9]{0,20})", raw)
                if not match:
                    raise HTTPException(
                        416, "Range non supporté", headers={"Content-Range": f"bytes */{size}"}
                    )
                start = int(match[1])
                end = min(int(match[2]), size - 1) if match[2] else size - 1
                if start > end or start >= size:
                    raise HTTPException(
                        416, "Range hors fichier", headers={"Content-Range": f"bytes */{size}"}
                    )
                status = 206
            await audit(user, "nas.download", root, "requested")
        except BaseException:
            os.close(fd)
            raise

    async def stream() -> AsyncIterator[bytes]:
        try:
            position = start
            while position <= end:
                block = os.pread(fd, min(65536, end - position + 1), position)
                if not block:
                    break
                position += len(block)
                yield block
                await asyncio.sleep(0)
        finally:
            os.close(fd)

    headers = {
        "Accept-Ranges": "bytes",
        "Content-Length": str(max(0, end - start + 1)),
        "Content-Disposition": 'attachment; filename="download.bin"',
        "X-Content-Type-Options": "nosniff",
        "Cache-Control": "no-store",
    }
    if status == 206:
        headers["Content-Range"] = f"bytes {start}-{end}/{size}"
    return StreamingResponse(
        stream(), status_code=status, headers=headers, media_type="application/octet-stream"
    )


@router.post("/trash", status_code=201)
async def trash(body: Folder, user: Operator) -> dict[str, str]:
    target = root_path(body.root)
    async with guarded(), lock:
        folder, name = parent(body.path)
        token = secrets.token_hex(24)
        await audit(user, "nas.trash", body.root, "requested")
        async with Session() as db:
            db.add(
                NasTrash(
                    id=token,
                    owner_id=user.id,
                    root=body.root,
                    original_path=body.path,
                    status="pending",
                    created_at=datetime.now(UTC),
                )
            )
            await db.commit()
            row = await db.get(NasTrash, token)
            assert row
            with (
                nas_fs.directory(target, user.id, folder) as src,
                nas_fs.directory(target, user.id) as home,
            ):
                nas_fs.deletable(src, name)
                nas_fs.rename_no_replace(src, name, home, ".trash-" + token, internal=True)
            row.status = "trashed"
            await db.commit()
        await audit(user, "nas.trash", body.root, "ok")
        return {"id": token, "status": "trashed"}


@router.get("/trash")
async def trash_list(user: CurrentUser) -> list[dict[str, object]]:
    if not settings.nas_enabled:
        raise HTTPException(403, "NAS désactivé")
    async with Session() as db:
        rows = await db.scalars(
            select(NasTrash)
            .where(
                NasTrash.owner_id == user.id,
                NasTrash.status.in_(["pending", "trashed", "restoring", "purging"]),
            )
            .order_by(NasTrash.created_at.desc())
            .limit(100)
        )
        return [
            {
                "id": row.id,
                "root": row.root,
                "path": row.original_path,
                "status": row.status,
                "created_at": row.created_at,
            }
            for row in rows
        ]


@router.post("/trash/{token}/restore")
async def restore(token: str, user: Operator) -> dict[str, str]:
    async with guarded(), lock, Session() as db:
        row = await db.get(NasTrash, token)
        if not row or row.owner_id != user.id or row.status != "trashed":
            raise HTTPException(404, "Entrée indisponible")
        target = root_path(row.root)
        folder, name = parent(row.original_path)
        await audit(user, "nas.restore", row.root, "requested")
        row.status = "restoring"
        await db.commit()
        try:
            with (
                nas_fs.directory(target, user.id) as home,
                nas_fs.directory(target, user.id, folder) as dst,
            ):
                # Noms internes seulement ; la source n'est jamais fournie par le client.
                temp = ".trash-" + row.id
                info = os.stat(temp, dir_fd=home, follow_symlinks=False)
                import stat

                if stat.S_ISLNK(info.st_mode) or info.st_dev != os.fstat(home).st_dev:
                    raise ValueError("Corbeille modifiée")
                nas_fs.rename_no_replace(home, temp, dst, name, internal=True)
        except FileExistsError:
            row.status = "trashed"
            await db.commit()
            raise HTTPException(409, "Destination occupée ; aucun remplacement") from None
        row.status = "restored"
        await db.commit()
        await audit(user, "nas.restore", row.root, "ok")
        return {"status": "restored"}


async def purge_trash() -> None:
    """Purge bornée après rétention, aucun retry d'une intention inconnue."""
    if not settings.nas_enabled or lock.locked():
        return
    from app import maintenance_mode

    if maintenance_mode.state.enabled:
        return
    async with lock, Session() as db:
        rows = list(
            await db.scalars(
                select(NasTrash)
                .where(
                    NasTrash.status == "trashed",
                    NasTrash.created_at
                    < datetime.now(UTC) - timedelta(days=settings.nas_trash_retention_days),
                )
                .limit(16)
            )
        )
        for row in rows:
            if row.root not in settings.nas_roots:
                continue
            row.status = "purging"
            db.add(
                Audit(
                    user_id=row.owner_id,
                    action="nas.trash.purge",
                    target=f"nas:{row.root}",
                    status="requested",
                )
            )
            await db.commit()
            try:
                with nas_fs.directory(root_path(row.root), row.owner_id) as home:
                    nas_fs.remove_tree(home, ".trash-" + row.id)
                row.status = "purged"
            except (OSError, ValueError):
                row.status = "unknown"
            await db.commit()


@router.get("/preview")
async def preview(user: CurrentUser, root: str, path: str = Query(max_length=1024)) -> object:
    from fastapi.responses import Response

    target = root_path(root)
    async with guarded():
        folder, name = parent(path)
        with nas_fs.directory(target, user.id, folder) as home:
            fd = nas_fs.regular(home, name)
        try:
            size = os.fstat(fd).st_size
            if size > 8388608:
                raise HTTPException(413, "Aperçu limité à 8 Mio ; utiliser téléchargement Range")
            content = os.pread(fd, size + 1, 0)
        finally:
            os.close(fd)
        media = "text/plain; charset=utf-8"
        if content.startswith(b"\x89PNG\r\n\x1a\n"):
            media = "image/png"
        elif content.startswith(b"\xff\xd8\xff"):
            media = "image/jpeg"
        elif content.startswith(b"%PDF-"):
            media = "application/pdf"
        elif content.startswith(b"OggS"):
            media = "audio/ogg"
        elif len(content) > 12 and content[4:8] == b"ftyp":
            media = "video/mp4"
        else:
            try:
                text = content.decode("utf-8", errors="strict")
                if "\x00" in text or len(content) > 262144:
                    raise ValueError("Texte non admissible")
            except (UnicodeError, ValueError):
                raise HTTPException(415, "Format non prévisualisable") from None
        await audit(user, "nas.download", root, "requested")
        return Response(
            content,
            media_type=media,
            headers={
                "X-Content-Type-Options": "nosniff",
                "Content-Security-Policy": "default-src 'none'; sandbox",
                "Cache-Control": "no-store",
                "Content-Disposition": 'attachment; filename="preview.bin"',
            },
        )


@router.get("/duplicates")
async def duplicates(user: Operator, root: str) -> dict[str, object]:
    target = root_path(root)
    if not heavy_allowed() or lock.locked():
        raise HTTPException(423, "Analyse lourde suspendue ou NAS occupé")
    async with guarded(), lock:
        await audit(user, "nas.duplicates", root, "requested")
        return await asyncio.to_thread(nas_fs.duplicates, target, user.id)


@router.get("/storage")
async def storage(user: CurrentUser, root: str) -> dict[str, object]:
    from pathlib import Path

    target = root_path(root)
    async with guarded():
        with nas_fs.directory(target, user.id) as fd:
            info = os.fstat(fd)
            space = os.fstatvfs(fd)
        # Le mountpoint configuré est identifié par son alias, jamais auto-monté.
        device = Path(f"/sys/dev/block/{os.major(info.st_dev)}:{os.minor(info.st_dev)}/device")

        def identify() -> str:
            return str(device.resolve()) if device.exists() else ""

        resolved = await asyncio.to_thread(identify)
        return {
            "root": root,
            "mounted": True,
            "usb": True if "/usb" in resolved else None,
            "mountpoint": root,
            "mountpoint_is_alias": True,
            "free_bytes": space.f_bavail * space.f_frsize,
            "total_bytes": space.f_blocks * space.f_frsize,
        }
