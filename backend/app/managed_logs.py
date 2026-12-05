"""Journal applicatif fermé et rotation privée ; aucun message libre/secret écrit."""

import json
import logging
import os
import re
import secrets
import stat
import time
from datetime import UTC, datetime

from app.cleanup import directory_fd
from app.core.config import settings

ARCHIVE = re.compile(r"^phonenas\.[0-9]{20}\.[a-f0-9]{16}\.log$")


class ManagedLog(logging.Handler):
    def __init__(self, path: str, max_bytes: int, backups: int, days: int) -> None:
        super().__init__()
        self.root = -1
        self.fd = -1
        self.root = directory_fd(path)
        self.max_bytes, self.backups, self.days = max_bytes, backups, days
        self.available = True
        try:
            self.open_current()
            self.purge()
        except BaseException:
            self.close()
            raise

    def open_current(self) -> None:
        fd = os.open(
            "phonenas.log",
            os.O_WRONLY | os.O_APPEND | os.O_CREAT | os.O_NOFOLLOW | os.O_NONBLOCK,
            0o600,
            dir_fd=self.root,
        )
        info = os.fstat(fd)
        if (
            not stat.S_ISREG(info.st_mode)
            or info.st_nlink != 1
            or info.st_uid != os.getuid()
            or info.st_mode & 0o077
        ):
            os.close(fd)
            raise ValueError("Journal non privé ou non régulier")
        self.fd = fd

    def purge(self) -> None:
        archives = []
        with os.scandir(self.root) as entries:
            for index, entry in enumerate(entries):
                if index >= 5000:
                    raise ValueError("Répertoire trop grand")
                if ARCHIVE.fullmatch(entry.name):
                    info = entry.stat(follow_symlinks=False)
                    if (
                        not stat.S_ISREG(info.st_mode)
                        or info.st_nlink != 1
                        or info.st_uid != os.getuid()
                        or info.st_mode & 0o077
                    ):
                        raise ValueError("Archive non privée")
                    archives.append((entry.name, info))
        archives.sort(reverse=True, key=lambda item: item[0])
        for index, (name, info) in enumerate(archives):
            if index >= self.backups or info.st_mtime < time.time() - self.days * 86400:
                current = os.stat(name, dir_fd=self.root, follow_symlinks=False)
                if (current.st_dev, current.st_ino, current.st_ctime_ns) != (
                    info.st_dev,
                    info.st_ino,
                    info.st_ctime_ns,
                ):
                    raise ValueError("Archive modifiée")
                os.unlink(name, dir_fd=self.root)

    def rotate(self) -> None:
        self.acquire()
        try:
            if not self.available:
                raise ValueError("Journal indisponible")
            info = os.fstat(self.fd)
            current = os.stat("phonenas.log", dir_fd=self.root, follow_symlinks=False)
            if (current.st_dev, current.st_ino, current.st_nlink) != (info.st_dev, info.st_ino, 1):
                raise ValueError("Journal remplacé")
            if info.st_size:
                name = f"phonenas.{time.time_ns():020d}.{secrets.token_hex(8)}.log"
                os.rename("phonenas.log", name, src_dir_fd=self.root, dst_dir_fd=self.root)
                os.close(self.fd)
                self.fd = -1
                self.open_current()
            self.purge()
        finally:
            self.release()

    def emit(self, record: logging.LogRecord) -> None:
        if not self.available:
            return
        try:
            # Ne lit jamais record.msg/args/exc_info ni les attributs libres.
            level = (
                record.levelname
                if record.levelname in {"DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"}
                else "INFO"
            )
            data = (
                json.dumps(
                    {
                        "ts": datetime.now(UTC).isoformat(),
                        "level": level,
                        "action": "app.event",
                        "status": "failed" if record.levelno >= logging.WARNING else "ok",
                    }
                )
                + "\n"
            ).encode()
            if os.fstat(self.fd).st_size + len(data) > self.max_bytes:
                self.rotate()
            if os.write(self.fd, data) != len(data):
                raise OSError("Écriture incomplète")
        except (OSError, ValueError):
            # Fail closed, sans handleError qui réimprime record.msg/args.
            self.available = False

    def close(self) -> None:
        self.acquire()
        try:
            self.available = False
            if self.fd >= 0:
                os.close(self.fd)
                self.fd = -1
            if self.root >= 0:
                os.close(self.root)
                self.root = -1
        finally:
            self.release()
            super().close()


handler: ManagedLog | None = None


def start() -> None:
    global handler
    if settings.managed_log_directory:
        handler = ManagedLog(
            settings.managed_log_directory,
            settings.managed_log_max_bytes,
            settings.managed_log_backups,
            settings.managed_log_retention_days,
        )
        logging.getLogger("app").addHandler(handler)


def stop() -> None:
    global handler
    if handler:
        logging.getLogger("app").removeHandler(handler)
        handler.close()
        handler = None


def rotate() -> None:
    if handler is None:
        raise ValueError("Journal géré désactivé")
    handler.rotate()
