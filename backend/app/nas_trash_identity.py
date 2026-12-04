"""Identité stable à travers rename, pas une frontière contre l'attaquant même UID."""

import hashlib
import json
import os
import stat


def identity(target: str, home: int, folder: int, name: str) -> str:
    space, info = os.fstat(home), os.stat(name, dir_fd=folder, follow_symlinks=False)
    if (
        info.st_dev != space.st_dev
        or not (stat.S_ISDIR(info.st_mode) or stat.S_ISREG(info.st_mode))
        or (stat.S_ISREG(info.st_mode) and info.st_nlink != 1)
        or info.st_uid != os.getuid()
    ):
        raise ValueError("Objet de corbeille non admissible")
    value = [
        target,
        space.st_dev,
        space.st_ino,
        info.st_dev,
        info.st_ino,
        stat.S_IFMT(info.st_mode),
    ]
    return hashlib.sha256(json.dumps(value).encode()).hexdigest()


def matches(expected: str, target: str, home: int, folder: int, name: str) -> bool:
    if not expected:
        return False
    try:
        return identity(target, home, folder, name) == expected
    except FileNotFoundError:
        return False
