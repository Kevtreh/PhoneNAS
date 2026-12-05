"""Snapshot SQLite natif cohérent (WAL inclus), privé, borné et annulable."""

import asyncio
import hashlib
import os
import re
import secrets
import sqlite3
import stat
import threading
import time
from contextlib import closing, suppress
from dataclasses import dataclass
from pathlib import Path
from urllib.parse import quote

from app.cleanup import directory_fd


@dataclass(frozen=True)
class Receipt:
    name: str
    size: int
    sha256: str


def copy_database(
    source: str, root: int, cap: int, max_files: int, cancelled: threading.Event
) -> Receipt:
    deadline = time.monotonic() + 30

    def check() -> None:
        if cancelled.is_set() or time.monotonic() > deadline:
            raise TimeoutError("Sauvegarde interrompue")

    entries = 0
    with os.scandir(root) as files:
        for index, entry in enumerate(files):
            if index >= 1000:
                raise ValueError("Répertoire de sauvegarde trop grand")
            if entry.name.startswith(("backup-", ".backup-")):
                entries += 1
    if entries >= max_files:
        raise ValueError("Archives à déplacer manuellement avant une nouvelle sauvegarde")
    name = "backup-" + secrets.token_hex(16) + ".sqlite3"
    part = "." + name + ".part"
    fd = os.open(part, os.O_CREAT | os.O_EXCL | os.O_RDWR | os.O_NOFOLLOW, 0o600, dir_fd=root)
    original = os.fstat(fd)
    os.close(fd)
    try:
        source_path = Path(source).absolute()
        with closing(
            sqlite3.connect(
                "file:" + quote(str(source_path), safe="/") + "?mode=ro", uri=True, timeout=2
            )
        ) as src:
            pages = int(src.execute("PRAGMA page_count").fetchone()[0])
            page_size = int(src.execute("PRAGMA page_size").fetchone()[0])
            free = os.fstatvfs(root)
            if (
                pages * page_size > cap
                or free.f_bavail * free.f_frsize < pages * page_size + 16777216
            ):
                raise ValueError("Taille/espace insuffisant")
            destination = f"file:/proc/self/fd/{root}/{part}?mode=rw"
            # Chemin via FD parent validé, pas de réévaluation de son chemin absolu.
            dst = sqlite3.connect(destination, uri=True, timeout=2)
            try:
                dst.set_progress_handler(
                    lambda: int(cancelled.is_set() or time.monotonic() > deadline), 1000
                )

                def progress(status: int, remaining: int, total: int) -> None:
                    check()
                    if total * page_size > cap:
                        raise ValueError("Base devenue trop grande")

                check()
                src.backup(dst, pages=64, progress=progress, sleep=0.01)
                if dst.execute("PRAGMA quick_check").fetchone() != ("ok",):
                    raise ValueError("Contrôle SQLite refusé")
            finally:
                dst.close()
        fd = os.open(part, os.O_RDONLY | os.O_NOFOLLOW, dir_fd=root)
        try:
            info = os.fstat(fd)
            if (
                not stat.S_ISREG(info.st_mode)
                or info.st_nlink != 1
                or info.st_mode & 0o077
                or info.st_uid != os.getuid()
                or info.st_size > cap
                or (info.st_dev, info.st_ino) != (original.st_dev, original.st_ino)
            ):
                raise ValueError("Snapshot remplacé/non privé")
            digest = hashlib.sha256()
            while data := os.read(fd, 65536):
                check()
                digest.update(data)
            os.fsync(fd)
        finally:
            os.close(fd)
        check()
        # Publication sans écrasement d'une archive existante.
        os.link(part, name, src_dir_fd=root, dst_dir_fd=root, follow_symlinks=False)
        os.unlink(part, dir_fd=root)
        os.fsync(root)
        return Receipt(name, info.st_size, digest.hexdigest())
    finally:
        with suppress(FileNotFoundError):
            os.unlink(part, dir_fd=root)


async def snapshot(source: str, directory: str, cap: int, max_files: int) -> Receipt:
    root = directory_fd(directory)
    try:
        if os.fstat(root).st_mode & 0o077:
            raise ValueError("Répertoire backup privé 0700 requis")
        cancelled = threading.Event()
        task = asyncio.create_task(
            asyncio.to_thread(copy_database, source, root, cap, max_files, cancelled)
        )
        try:
            return await asyncio.shield(task)
        except asyncio.CancelledError:
            cancelled.set()
            # Récolter le thread AVANT fermeture du FD parent ou libération du verrou.
            while not task.done():
                with suppress(Exception, asyncio.CancelledError):
                    await asyncio.shield(task)
            with suppress(Exception, asyncio.CancelledError):
                task.result()
            raise
    finally:
        os.close(root)


def available(directory: str, name: str | None, size: int | None) -> bool:
    if not name or not re.fullmatch(r"backup-[a-f0-9]{32}\.sqlite3", name) or size is None:
        return False
    root = fd = -1
    try:
        root = directory_fd(directory)
        if os.fstat(root).st_mode & 0o077:
            return False
        fd = os.open(name, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK, dir_fd=root)
        info = os.fstat(fd)
        return (
            stat.S_ISREG(info.st_mode)
            and info.st_nlink == 1
            and info.st_uid == os.getuid()
            and not info.st_mode & 0o077
            and info.st_size == size
        )
    except (OSError, ValueError):
        return False
    finally:
        if fd >= 0:
            os.close(fd)
        if root >= 0:
            os.close(root)
