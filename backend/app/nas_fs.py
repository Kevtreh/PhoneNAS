"""Confinement Linux/Termux par dir_fd ; aucun chemin utilisateur absolu."""

import os
import stat
import unicodedata
from collections.abc import Iterator
from contextlib import contextmanager, suppress
from pathlib import Path

DIRECTORY = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW | os.O_CLOEXEC


def parts(path: str) -> list[str]:
    if not path:
        return []
    segments = path.split("/")
    if (
        len(path.encode("utf-8")) > 1024
        or len(segments) > 16
        or any(
            p in {"", ".", ".."}
            or p.startswith(".")
            or len(p.encode("utf-8")) > 128
            or any(unicodedata.category(c).startswith("C") or c in "\\:%" for c in p)
            for p in segments
        )
    ):
        raise ValueError("Chemin refusé")
    return segments


@contextmanager
def directory(root: str, user_id: int, path: str = "") -> Iterator[int]:
    # Ouvre aussi chaque composant de la racine sans suivre de lien.
    target = Path(root)
    if not target.is_absolute() or ".." in target.parts or user_id < 1:
        raise ValueError("Racine invalide")
    fd = os.open("/", DIRECTORY)
    try:
        for name in target.parts[1:]:
            new = os.open(name, DIRECTORY, dir_fd=fd)
            os.close(fd)
            fd = new
        info = os.fstat(fd)
        if info.st_uid != os.getuid() or info.st_mode & 0o077:
            raise ValueError("Racine privée 0700 requise")
        name = f"user-{user_id}"
        with suppress(FileExistsError):
            os.mkdir(name, mode=0o700, dir_fd=fd)
        new = os.open(name, DIRECTORY, dir_fd=fd)
        os.close(fd)
        fd = new
        info = os.fstat(fd)
        if info.st_uid != os.getuid() or info.st_mode & 0o077:
            raise ValueError("Espace privé requis")
        device = info.st_dev
        for component in parts(path):
            new = os.open(component, DIRECTORY, dir_fd=fd)
            if os.fstat(new).st_dev != device:
                os.close(new)
                raise ValueError("Montage traversant refusé")
            os.close(fd)
            fd = new
        yield fd
    finally:
        os.close(fd)


def regular(fd: int, name: str, flags: int = os.O_RDONLY) -> int:
    if len(parts(name)) != 1:
        raise ValueError("Nom invalide")
    opened = os.open(name, flags | os.O_NOFOLLOW | os.O_CLOEXEC | os.O_NONBLOCK, dir_fd=fd)
    info = os.fstat(opened)
    if not stat.S_ISREG(info.st_mode) or info.st_nlink != 1 or info.st_dev != os.fstat(fd).st_dev:
        os.close(opened)
        raise ValueError("Fichier non ordinaire ou lié")
    return opened


def usage(fd: int, budget: list[int] | None = None, depth: int = 0) -> int:
    remaining = budget if budget is not None else [10000]
    if depth > 16:
        raise ValueError("Profondeur maximale")
    total = 0
    with os.scandir(fd) as entries:
        for entry in entries:
            remaining[0] -= 1
            if remaining[0] < 0:
                raise ValueError("Inventaire trop grand")
            info = entry.stat(follow_symlinks=False)
            if info.st_dev != os.fstat(fd).st_dev or stat.S_ISLNK(info.st_mode):
                raise ValueError("Lien ou montage refusé")
            if stat.S_ISDIR(info.st_mode):
                child = os.open(entry.name, DIRECTORY, dir_fd=fd)
                try:
                    total += usage(child, remaining, depth + 1)
                finally:
                    os.close(child)
            elif stat.S_ISREG(info.st_mode) and info.st_nlink == 1:
                total += info.st_size
            else:
                raise ValueError("Type refusé")
    return total


def listing(root: str, user_id: int, path: str) -> list[dict[str, object]]:
    result: list[dict[str, object]] = []
    with directory(root, user_id, path) as fd, os.scandir(fd) as entries:
        for index, entry in enumerate(entries):
            if index >= 1000:
                raise ValueError("Dossier trop grand")
            if entry.name.startswith("."):
                continue
            try:
                parts(entry.name)
            except ValueError:
                continue
            info = entry.stat(follow_symlinks=False)
            if info.st_dev != os.fstat(fd).st_dev:
                continue
            kind = (
                "directory"
                if stat.S_ISDIR(info.st_mode)
                else "file"
                if stat.S_ISREG(info.st_mode) and info.st_nlink == 1
                else None
            )
            if kind:
                result.append(
                    {
                        "name": entry.name,
                        "kind": kind,
                        "bytes": info.st_size if kind == "file" else None,
                    }
                )
    return sorted(result, key=lambda item: str(item["name"]))


def rename_no_replace(src: int, name: str, dst: int, new: str, *, internal: bool = False) -> None:
    """renameat2 atomique sans écrasement ; absence libc supportée en refus fermé."""
    import ctypes
    import errno

    if not internal and (len(parts(name)) != 1 or len(parts(new)) != 1):
        raise ValueError("Nom invalide")
    libc = ctypes.CDLL(None, use_errno=True)
    function = getattr(libc, "renameat2", None)
    if function is None:
        raise OSError(errno.ENOSYS, "renameat2 indisponible")
    function.argtypes = [
        ctypes.c_int,
        ctypes.c_char_p,
        ctypes.c_int,
        ctypes.c_char_p,
        ctypes.c_uint,
    ]
    function.restype = ctypes.c_int
    if function(src, os.fsencode(name), dst, os.fsencode(new), 1) != 0:
        code = ctypes.get_errno()
        raise OSError(code, "Déplacement non confirmé")


def deletable(fd: int, name: str) -> None:
    info = os.stat(name, dir_fd=fd, follow_symlinks=False)
    if info.st_dev != os.fstat(fd).st_dev:
        raise ValueError("Montage refusé")
    if stat.S_ISDIR(info.st_mode):
        child = os.open(name, DIRECTORY, dir_fd=fd)
        try:
            usage(child)
        finally:
            os.close(child)
    else:
        opened = regular(fd, name)
        os.close(opened)


def remove_tree(fd: int, name: str, budget: list[int] | None = None) -> None:
    """Seulement sous corbeille privée ; liens jamais suivis, bornes fail closed."""
    remaining = budget if budget is not None else [10000]
    remaining[0] -= 1
    if remaining[0] < 0:
        raise ValueError("Limite de purge")
    info = os.stat(name, dir_fd=fd, follow_symlinks=False)
    if info.st_dev != os.fstat(fd).st_dev:
        raise ValueError("Montage refusé")
    if stat.S_ISDIR(info.st_mode):
        child = os.open(name, DIRECTORY, dir_fd=fd)
        try:
            # 16 niveaux admis lors de la mise à la corbeille, pas de récursion arbitraire.
            usage(child)
            with os.scandir(child) as entries:
                for entry in entries:
                    remove_tree(child, entry.name, remaining)
        finally:
            os.close(child)
        os.rmdir(name, dir_fd=fd)
    elif stat.S_ISREG(info.st_mode) and info.st_nlink == 1:
        os.unlink(name, dir_fd=fd)
    else:
        raise ValueError("Type non purgeable")


def duplicates(root: str, user_id: int) -> dict[str, object]:
    import hashlib
    import time

    groups: dict[tuple[int, str], list[str]] = {}
    remaining = [67108864, 1000]
    deadline = time.monotonic() + 3

    def walk(fd: int, prefix: str, depth: int) -> None:
        if depth > 16:
            raise ValueError("Profondeur")
        with os.scandir(fd) as entries:
            for entry in entries:
                if entry.name.startswith("."):
                    continue
                parts(entry.name)
                remaining[1] -= 1
                if remaining[1] < 0 or time.monotonic() > deadline:
                    raise ValueError("Limite")
                info = entry.stat(follow_symlinks=False)
                if info.st_dev != os.fstat(fd).st_dev:
                    raise ValueError("Montage")
                path = prefix + entry.name
                if stat.S_ISDIR(info.st_mode):
                    child = os.open(entry.name, DIRECTORY, dir_fd=fd)
                    try:
                        walk(child, path + "/", depth + 1)
                    finally:
                        os.close(child)
                else:
                    opened = regular(fd, entry.name)
                    try:
                        before = os.fstat(opened)
                        remaining[0] -= before.st_size
                        if remaining[0] < 0:
                            raise ValueError("Limite octets")
                        digest = hashlib.sha256()
                        position = 0
                        while position < before.st_size:
                            if time.monotonic() > deadline:
                                raise ValueError("Délai")
                            block = os.pread(
                                opened, min(65536, before.st_size - position), position
                            )
                            if not block:
                                raise ValueError("Fichier modifié")
                            digest.update(block)
                            position += len(block)
                        after = os.fstat(opened)
                        if (before.st_size, before.st_mtime_ns, before.st_ctime_ns) != (
                            after.st_size,
                            after.st_mtime_ns,
                            after.st_ctime_ns,
                        ):
                            raise ValueError("Fichier modifié")
                        groups.setdefault((before.st_size, digest.hexdigest()), []).append(path)
                    finally:
                        os.close(opened)

    with directory(root, user_id) as fd:
        walk(fd, "", 0)
    return {
        "groups": [
            {"bytes": size, "paths": paths} for (size, _), paths in groups.items() if len(paths) > 1
        ],
        "status": "ok",
        "algorithm": "sha256",
        "read_bytes": 67108864 - remaining[0],
    }


SYS_BLOCK = Path("/sys/dev/block")


def usb_probe(major: int, minor: int) -> bool | None:
    """Sonde lecture seule sysfs ; absence/inaccessible ne signifie pas USB absent."""
    try:
        device = SYS_BLOCK / f"{major}:{minor}" / "device"
        return True if device.exists() and "/usb" in str(device.resolve()) else None
    except OSError:
        return None
