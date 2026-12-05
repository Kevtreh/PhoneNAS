import json
import logging
import os
import time
from pathlib import Path

import pytest

from app import managed_logs
from app.core.config import settings
from app.service_logs import tail


def event(handler: managed_logs.ManagedLog) -> None:
    handler.handle(
        logging.LogRecord(
            "app.test", logging.ERROR, "", 0, "private-token %s", ("private-password",), None
        )
    )


def test_managed_rotation_retention_and_no_secrets(tmp_path: Path) -> None:
    root = tmp_path / "private"
    root.mkdir(mode=0o700)
    handler = managed_logs.ManagedLog(str(root), 400, 2, 1)
    try:
        for _ in range(20):
            event(handler)
        archives = list(root.glob("phonenas.*.log"))
        assert 1 <= len(archives) <= 2
        for path in root.iterdir():
            assert path.stat().st_mode & 0o077 == 0
            assert "private-" not in path.read_text()
            for line in path.read_text().splitlines():
                assert json.loads(line)["action"] == "app.event"
        assert tail(str(root / "phonenas.log"), "")[0]["status"] == "failed"
        for path in archives:
            os.utime(path, (time.time() - 2 * 86400, time.time() - 2 * 86400))
        handler.purge()
        assert list(root.glob("phonenas.*.log")) == []
    finally:
        handler.close()
        handler.close()


def test_managed_log_symlinks_and_nonprivate_rejected(tmp_path: Path) -> None:
    root = tmp_path / "private"
    root.mkdir(mode=0o700)
    outside = tmp_path / "outside"
    outside.write_text("unchanged")
    (root / "phonenas.log").symlink_to(outside)
    with pytest.raises(OSError):
        managed_logs.ManagedLog(str(root), 1000, 2, 1)
    assert outside.read_text() == "unchanged"
    (root / "phonenas.log").unlink()
    (root / "phonenas.log").write_text("nonprivate")
    (root / "phonenas.log").chmod(0o644)
    with pytest.raises(ValueError):
        managed_logs.ManagedLog(str(root), 1000, 2, 1)


def test_archive_symlink_never_deleted(tmp_path: Path) -> None:
    root = tmp_path / "private"
    root.mkdir(mode=0o700)
    handler = managed_logs.ManagedLog(str(root), 1000, 1, 1)
    outside = tmp_path / "outside"
    outside.write_text("unchanged")
    link = root / ("phonenas." + "0" * 20 + "." + "a" * 16 + ".log")
    link.symlink_to(outside)
    try:
        with pytest.raises(ValueError):
            handler.rotate()
        assert outside.read_text() == "unchanged" and link.is_symlink()
    finally:
        handler.close()


def test_replacement_fails_closed_and_lifecycle(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    root = tmp_path / "private"
    root.mkdir(mode=0o700)
    monkeypatch.setattr(settings, "managed_log_directory", str(root))
    managed_logs.start()
    handler = managed_logs.handler
    assert handler is not None
    try:
        event(handler)
        (root / "phonenas.log").rename(root / "saved")
        (root / "phonenas.log").write_text("replacement")
        with pytest.raises(ValueError):
            handler.rotate()
        assert (root / "phonenas.log").read_text() == "replacement"
    finally:
        managed_logs.stop()
    assert managed_logs.handler is None
    with pytest.raises(ValueError):
        managed_logs.rotate()
