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

from app import nas_fs, nas_trash_identity
from app.core.auth import CurrentUser
from app.core.config import settings
from app.core.database import Audit, NasTrash, Session, User
from app.power import heavy_allowed
from app.service_actions import operator

router = APIRouter(prefix="/api/v1/nas", tags=["nas"])
Operator = Annotated[User, Depends(operator)]
lock = asyncio.Lock()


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


@router.api_route("/download", methods=["GET", "HEAD"])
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
                match = re.fullmatch(r"bytes=([0-9]{0,20})-([0-9]{0,20})", raw)
                if not match or not any(match.groups()) or size == 0:
                    raise HTTPException(
                        416, "Range non supporté", headers={"Content-Range": f"bytes */{size}"}
                    )
                if not match[1]:
                    suffix = int(match[2])
                    start = max(0, size - suffix)
                    end = size - 1
                    if suffix == 0:
                        start = size
                else:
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
            if request.method == "HEAD":
                return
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
        with (
            nas_fs.directory(target, user.id, folder) as src,
            nas_fs.directory(target, user.id) as home,
        ):
            nas_fs.deletable(src, name)
            fingerprint = nas_trash_identity.identity(target, home, src, name)
            async with Session() as db:
                row = NasTrash(
                    id=token,
                    owner_id=user.id,
                    root=body.root,
                    original_path=body.path,
                    status="pending",
                    fingerprint=fingerprint,
                    created_at=datetime.now(UTC),
                )
                db.add(row)
                await db.commit()
                nas_fs.rename_no_replace(src, name, home, ".trash-" + token, internal=True)
                os.fsync(src)
                os.fsync(home)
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
                NasTrash.status.in_(
                    ["pending", "trashed", "restoring", "purging", "unknown", "missing"]
                ),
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
        if not row.fingerprint:
            raise HTTPException(409, "Entrée ancienne sans identité ; inspection manuelle requise")
        try:
            with (
                nas_fs.directory(target, user.id) as home,
                nas_fs.directory(target, user.id, folder) as dst,
            ):
                temp = ".trash-" + row.id
                if not nas_trash_identity.matches(row.fingerprint, target, home, home, temp):
                    raise ValueError("Identité corbeille modifiée")
                row.status = "restoring"
                await db.commit()
                nas_fs.rename_no_replace(home, temp, dst, name, internal=True)
                os.fsync(home)
                os.fsync(dst)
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
            if row.root not in settings.nas_roots or not row.fingerprint:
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
                    if not nas_trash_identity.matches(
                        row.fingerprint, root_path(row.root), home, home, ".trash-" + row.id
                    ):
                        raise ValueError("Identité corbeille modifiée")
                    nas_fs.remove_tree(home, ".trash-" + row.id)
                    os.fsync(home)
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


@router.get("/protocols")
async def protocols(user: Operator) -> dict[str, object]:
    import shutil

    if not settings.nas_enabled:
        raise HTTPException(403, "NAS désactivé")
    # Découverte uniquement : aucune exécution, installation, configuration ou écoute réseau.
    installed = await asyncio.to_thread(
        lambda: {
            name: shutil.which(name) is not None
            for name in ("sshd", "sftp-server", "smbd", "rsync")
        }
    )
    return {
        "installed": installed,
        "webdav_readonly_enabled": settings.nas_webdav_enabled,
        "sftp_smb_managed": False,
        "isolation_validated": False,
        "status": "explicit_host_isolation_and_network_approval_required",
    }


class TrashReconcile(BaseModel):
    model_config = ConfigDict(extra="forbid")
    confirm: bool = False


@router.post("/trash/{token}/reconcile")
async def reconcile_trash(token: str, body: TrashReconcile, user: Operator) -> dict[str, str]:
    if not body.confirm:
        raise HTTPException(422, "Confirmer l'inspection sans replay")
    async with guarded(), lock, Session() as db:
        row = await db.get(NasTrash, token)
        if not row or row.owner_id != user.id:
            raise HTTPException(404, "Entrée absente")
        if row.status not in {"pending", "restoring", "purging", "unknown"} or not row.fingerprint:
            raise HTTPException(409, "Entrée non réconciliable automatiquement")
        target = root_path(row.root)
        await audit(user, "nas.trash.reconcile", row.root, "requested")
        with nas_fs.directory(target, user.id) as home:
            folder, name = parent(row.original_path)
            internal = nas_trash_identity.matches(
                row.fingerprint, target, home, home, ".trash-" + row.id
            )
            original = False
            try:
                with nas_fs.directory(target, user.id, folder) as src:
                    original = nas_trash_identity.matches(row.fingerprint, target, home, src, name)
            except FileNotFoundError:
                pass
            # Une purge commencée n'est jamais rendue éligible à une nouvelle purge automatique.
            if row.status in {"purging", "unknown"}:
                row.status = "unknown" if internal or original else "missing"
            elif internal and not original:
                row.status = "trashed"
            elif original and not internal:
                row.status = "restored" if row.status == "restoring" else "cancelled"
            else:
                raise HTTPException(409, "Identité absente ou ambiguë ; inspection requise")
            await db.commit()
            return {"status": row.status}
