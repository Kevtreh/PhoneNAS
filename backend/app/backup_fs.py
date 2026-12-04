"""Inventaire SHA-256 borné et rsync sans shell, liens ni écrasement d'une cible existante."""

import asyncio
import hashlib
import json
import os
import shutil
import stat
import time
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path

from app import nas_fs


@contextmanager
def store(path: str) -> Iterator[int]:
    target = Path(path)
    if not path or not target.is_absolute() or ".." in target.parts:
        raise ValueError("Destination absente")
    fd = os.open("/", nas_fs.DIRECTORY)
    try:
        for part in target.parts[1:]:
            new = os.open(part, nas_fs.DIRECTORY, dir_fd=fd)
            os.close(fd)
            fd = new
        info = os.fstat(fd)
        if info.st_uid != os.getuid() or info.st_mode & 0o077:
            raise ValueError("Destination 0700 requise")
        yield fd
    finally:
        os.close(fd)


def inventory(fd: int, maximum: int) -> tuple[dict[str, str], int]:
    manifest: dict[str, str] = {}
    count, total = 0, 0
    deadline = time.monotonic() + 10
    device = os.fstat(fd).st_dev

    def walk(folder: int, prefix: str, depth: int) -> None:
        nonlocal count, total
        if depth > 16:
            raise ValueError("Profondeur")
        with os.scandir(folder) as entries:
            for entry in entries:
                count += 1
                if count > 1000 or time.monotonic() > deadline:
                    raise ValueError("Inventaire borné")
                nas_fs.parts(entry.name)
                info = entry.stat(follow_symlinks=False)
                if info.st_dev != device:
                    raise ValueError("Montage traversant")
                name = prefix + entry.name
                if stat.S_ISDIR(info.st_mode):
                    child = os.open(entry.name, nas_fs.DIRECTORY, dir_fd=folder)
                    try:
                        manifest[name + "/"] = "directory"
                        walk(child, name + "/", depth + 1)
                    finally:
                        os.close(child)
                else:
                    opened = nas_fs.regular(folder, entry.name)
                    try:
                        before = os.fstat(opened)
                        total += before.st_size
                        if total > maximum:
                            raise ValueError("Budget sauvegarde dépassé")
                        digest = hashlib.sha256()
                        offset = 0
                        while offset < before.st_size:
                            if time.monotonic() > deadline:
                                raise ValueError("Inventaire expiré")
                            block = os.pread(opened, min(65536, before.st_size - offset), offset)
                            if not block:
                                raise ValueError("Source modifiée")
                            digest.update(block)
                            offset += len(block)
                        after = os.fstat(opened)
                        if (
                            before.st_ino,
                            before.st_size,
                            before.st_mtime_ns,
                            before.st_ctime_ns,
                        ) != (after.st_ino, after.st_size, after.st_mtime_ns, after.st_ctime_ns):
                            raise ValueError("Source instable")
                        manifest[name] = digest.hexdigest()
                    finally:
                        os.close(opened)

    walk(fd, "", 0)
    return manifest, total


async def copy(source: int, target: int, max_bytes: int) -> None:
    executable = shutil.which("rsync")
    if not executable:
        raise ValueError("rsync absent")
    # FDs conservés ouverts jusqu'à terminaison effective de l'enfant, y compris annulation.
    process = await asyncio.create_subprocess_exec(
        executable,
        "--recursive",
        "--times",
        "--checksum",
        "--no-links",
        "--safe-links",
        "--no-devices",
        "--no-specials",
        f"--max-size={max_bytes}",
        "--",
        f"/proc/self/fd/{source}/",
        f"/proc/self/fd/{target}/",
        pass_fds=(source, target),
        stdout=asyncio.subprocess.DEVNULL,
        stderr=asyncio.subprocess.DEVNULL,
        env={"PATH": str(Path(executable).parent), "LANG": "C"},
    )
    try:
        async with asyncio.timeout(60):
            code = await process.wait()
        if code:
            raise ValueError("rsync échoué")
    finally:
        if process.returncode is None:
            process.kill()
            await asyncio.shield(process.wait())


def write_manifest(fd: int, manifest: dict[str, str]) -> None:
    data = json.dumps(manifest, sort_keys=True).encode()
    opened = os.open(
        "manifest.json", os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600, dir_fd=fd
    )
    try:
        with os.fdopen(opened, "wb", closefd=False) as output:
            output.write(data)
            output.flush()
            os.fsync(opened)
    finally:
        os.close(opened)
    os.fsync(fd)


def read_manifest(fd: int) -> dict[str, str]:
    opened = nas_fs.regular(fd, "manifest.json")
    try:
        size = os.fstat(opened).st_size
        if size > 1200000:
            raise ValueError("Manifeste trop grand")
        value = json.loads(os.pread(opened, size, 0))
        if not isinstance(value, dict) or any(
            not isinstance(k, str) or not isinstance(v, str) for k, v in value.items()
        ):
            raise ValueError("Manifeste invalide")
        return value
    finally:
        os.close(opened)


def sync_tree(fd: int) -> None:
    # Appelé seulement après inventaire borné, sous verrou NAS mono-worker.
    with os.scandir(fd) as entries:
        for entry in entries:
            if entry.is_dir(follow_symlinks=False):
                child = os.open(entry.name, nas_fs.DIRECTORY, dir_fd=fd)
                try:
                    sync_tree(child)
                finally:
                    os.close(child)
            else:
                child = nas_fs.regular(fd, entry.name)
                try:
                    os.fsync(child)
                finally:
                    os.close(child)
    os.fsync(fd)
