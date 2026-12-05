import asyncio
import hashlib
import os
import shutil
import threading
from datetime import UTC, datetime, timedelta
from pathlib import Path

import httpx
import pytest
from sqlalchemy import select
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from app import maintenance_mode, power, sqlite_backup
from app.core.config import settings
from app.core.database import Audit, MaintenanceState, User
from app.service_actions import ServiceActions


async def admin(client: httpx.AsyncClient) -> dict[str, str]:
    login = await client.post(
        "/api/v1/auth/login", json={"username": "admin", "password": "a-long-test-password"}
    )
    return {"Authorization": "Bearer " + login.json()["access_token"]}


async def enter(client: httpx.AsyncClient, headers: dict[str, str]) -> dict:
    current = (await client.get("/api/v1/maintenance/mode", headers=headers)).json()
    response = await client.put(
        "/api/v1/maintenance/mode",
        headers=headers,
        json={"enabled": True, "version": current["version"], "confirm": True},
    )
    assert response.status_code == 200
    return response.json()


async def test_mode_durable_blocks_heavy_and_rbac(client: httpx.AsyncClient) -> None:
    headers = await admin(client)
    assert maintenance_mode.Cache().enabled  # fail closed avant startup
    assert (await client.get("/api/v1/maintenance/mode")).status_code == 401
    state = await enter(client, headers)
    assert state["enabled"] and not power.heavy_allowed()
    maintenance_mode.state.enabled = False
    await maintenance_mode.load()
    assert maintenance_mode.state.enabled
    assert (
        await client.put(
            "/api/v1/maintenance/mode",
            headers=headers,
            json={"enabled": False, "version": 0, "confirm": True},
        )
    ).status_code == 409
    assert (
        await client.put(
            "/api/v1/maintenance/mode",
            headers=headers,
            json={"enabled": False, "version": state["version"], "confirm": False},
        )
    ).status_code == 422
    async with maintenance_mode.Session() as db:
        user = await db.get(User, 1)
        assert user is not None
        user.role = "operator"
        await db.commit()
    assert (await client.get("/api/v1/maintenance/mode", headers=headers)).status_code == 200
    assert (
        await client.put(
            "/api/v1/maintenance/mode",
            headers=headers,
            json={"enabled": False, "version": state["version"], "confirm": True},
        )
    ).status_code == 403


async def test_backup_restore_receipt_and_restart_gate(
    client: httpx.AsyncClient, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    headers = await admin(client)
    state = await enter(client, headers)
    path = "/api/v1/maintenance/mode/backup"
    body = {"version": state["version"], "confirm": True}
    assert (await client.post(path, headers=headers, json=body)).status_code == 403
    root = tmp_path / "backups"
    root.mkdir(mode=0o700)
    monkeypatch.setattr(settings, "maintenance_backup_directory", str(root))
    monkeypatch.setattr(settings, "service_actions_enabled", True)
    monkeypatch.setattr(settings, "managed_services", ("sync",))
    commands = []

    async def runner(*args: str) -> str:
        commands.append(args)
        return "run: sync: (pid 1) 2s" if args[:2] == ("sv", "status") else "ok"

    engine = ServiceActions(runner=runner)
    from fastapi import HTTPException

    with pytest.raises(HTTPException) as gate:
        await engine.execute("sync", "restart", 1, None)
    assert gate.value.status_code == 423 and commands == []
    result = await client.post(path, headers=headers, json=body)
    assert result.status_code == 200, result.text
    receipt = result.json()
    assert receipt["enabled"] and receipt["backup_status"] == "ready"
    assert receipt["backup_bytes"] > 0
    assert str(tmp_path) not in result.text and "backup_name" not in result.text
    files = list(root.iterdir())
    assert len(files) == 1 and files[0].stat().st_mode & 0o077 == 0
    async with maintenance_mode.Session() as db:
        row = await db.get(MaintenanceState, 1)
        assert (
            row is not None
            and row.backup_sha256 == hashlib.sha256(files[0].read_bytes()).hexdigest()
        )
    # Restauration d'essai isolée : lire les données et l'état de sécurité du snapshot.
    restored_path = tmp_path / "restoration-isolee.sqlite3"
    shutil.copyfile(files[0], restored_path)
    restored = create_async_engine(f"sqlite+aiosqlite:///{restored_path}")
    async with async_sessionmaker(restored)() as db:
        assert await db.scalar(select(User.username)) == "admin"
        snapshot_state = await db.get(MaintenanceState, 1)
        assert snapshot_state is not None and snapshot_state.enabled
    await restored.dispose()
    await engine.execute("sync", "restart", 1, None)
    assert commands[0] == ("sv", "-w", "1", "restart", "sync")
    files[0].unlink()  # uniquement le snapshot du test
    with pytest.raises(HTTPException) as missing:
        await engine.execute("sync", "restart", 1, None)
    assert missing.value.status_code == 423


async def test_failed_backup_keeps_mode_and_closed_gate(
    client: httpx.AsyncClient, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    headers = await admin(client)
    state = await enter(client, headers)
    root = tmp_path / "not-private"
    root.mkdir(mode=0o755)
    monkeypatch.setattr(settings, "maintenance_backup_directory", str(root))
    response = await client.post(
        "/api/v1/maintenance/mode/backup",
        headers=headers,
        json={"version": state["version"], "confirm": True},
    )
    assert response.json()["backup_status"] == "failed" and response.json()["enabled"]
    assert not power.heavy_allowed() and list(root.iterdir()) == []
    state = response.json()
    disabled = await client.put(
        "/api/v1/maintenance/mode",
        headers=headers,
        json={"enabled": False, "version": state["version"], "confirm": True},
    )
    assert not disabled.json()["enabled"] and not maintenance_mode.state.enabled


async def test_unknown_after_crash_and_stale_finalization(client: httpx.AsyncClient) -> None:
    headers = await admin(client)
    state = await enter(client, headers)
    async with maintenance_mode.Session() as db:
        row = await db.get(MaintenanceState, 1)
        assert row is not None
        row.backup_status = "running"
        await db.commit()
    await maintenance_mode.load()
    assert (await client.get("/api/v1/maintenance/mode", headers=headers)).json()[
        "backup_status"
    ] == "unknown"
    disabled = await client.put(
        "/api/v1/maintenance/mode",
        headers=headers,
        json={"enabled": False, "version": state["version"], "confirm": True},
    )
    view = await maintenance_mode.finish(
        sqlite_backup.Receipt("ignored", 1, "a" * 64), "ready", 1, state["version"]
    )
    assert (
        not view.enabled
        and view.backup_status == "none"
        and view.version == disabled.json()["version"]
    )


async def test_auto_repair_suspended_and_restart_backup_expires(
    client: httpx.AsyncClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    from app import auto_repair
    from app.providers.collector import Snapshot

    await enter(client, await admin(client))
    monkeypatch.setattr(settings, "auto_repair_enabled", True)
    monkeypatch.setattr(settings, "service_actions_enabled", True)

    async def no_command(*args: str) -> str:
        raise AssertionError("Maintenance = pas de réparation")

    monkeypatch.setattr(auto_repair, "actions", ServiceActions(runner=no_command))
    now = datetime.now(UTC)
    await auto_repair.evaluate(Snapshot(timestamp=now, metrics={"services": {"sync": "down"}}), now)
    async with maintenance_mode.Session() as db:
        row = await db.get(MaintenanceState, 1)
        assert row is not None
        row.backup_status = "ready"
        row.backup_at = now - timedelta(seconds=901)
        await db.commit()
    monkeypatch.setattr(settings, "managed_services", ("sync",))
    from fastapi import HTTPException

    with pytest.raises(HTTPException) as expired:
        await ServiceActions(runner=no_command).execute("sync", "restart", 1, None)
    assert expired.value.status_code == 423


async def test_snapshot_cancel_reaps_thread_before_closing_root(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    root = tmp_path / "backups"
    root.mkdir(mode=0o700)
    started = threading.Event()
    finished = threading.Event()

    def copying(source, root_fd, cap, max_files, cancelled):
        started.set()
        cancelled.wait(5)
        os.fstat(root_fd)  # le FD ne doit pas être fermé pendant le thread
        finished.set()
        raise TimeoutError()

    monkeypatch.setattr(sqlite_backup, "copy_database", copying)
    task = asyncio.create_task(sqlite_backup.snapshot("unused", str(root), 1048576, 7))
    await asyncio.to_thread(started.wait, 2)
    task.cancel()
    with pytest.raises(asyncio.CancelledError):
        await task
    assert finished.is_set()


async def test_backup_file_limit_no_automatic_deletion(
    client: httpx.AsyncClient, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    headers = await admin(client)
    state = await enter(client, headers)
    root = tmp_path / "backups"
    root.mkdir(mode=0o700)
    monkeypatch.setattr(settings, "maintenance_backup_directory", str(root))
    monkeypatch.setattr(settings, "maintenance_backup_max_files", 1)
    old = root / "backup-keep.sqlite3"
    old.write_text("keep")
    result = await client.post(
        "/api/v1/maintenance/mode/backup",
        headers=headers,
        json={"version": state["version"], "confirm": True},
    )
    assert result.json()["backup_status"] == "failed" and old.read_text() == "keep"
    async with maintenance_mode.Session() as db:
        audits = list(await db.scalars(select(Audit).where(Audit.action == "maintenance.backup")))
        assert {row.status for row in audits} == {"requested", "failed"}


async def test_snapshot_refuses_symlinks_oversize_and_thermal_pause(
    client: httpx.AsyncClient, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    headers = await admin(client)
    state = await enter(client, headers)
    root = tmp_path / "private"
    root.mkdir(mode=0o700)
    link = tmp_path / "link"
    link.symlink_to(root, target_is_directory=True)
    async with maintenance_mode.Session() as db:
        source = db.get_bind().engine.url.database
        assert source is not None
    with pytest.raises(OSError):
        await sqlite_backup.snapshot(source, str(link), 1048576, 7)
    with pytest.raises(ValueError):
        await sqlite_backup.snapshot(source, str(root), 1, 7)
    assert list(root.iterdir()) == []
    monkeypatch.setattr(settings, "maintenance_backup_directory", str(root))
    monkeypatch.setattr(power, "policy", power.Policy(pause_heavy=True))
    response = await client.post(
        "/api/v1/maintenance/mode/backup",
        headers=headers,
        json={"version": state["version"], "confirm": True},
    )
    assert response.status_code == 423 and list(root.iterdir()) == []
    fake = "backup-" + "a" * 32 + ".sqlite3"
    (root / fake).symlink_to(tmp_path / "outside")
    assert not sqlite_backup.available(str(root), fake, 1)
    assert not sqlite_backup.available(str(root), "../outside", 1)


@pytest.mark.parametrize("action", ["metrics.purge", "database.optimize", "logs.rotate"])
async def test_new_heavy_schedules_rejected_in_mode(
    client: httpx.AsyncClient, monkeypatch: pytest.MonkeyPatch, action: str
) -> None:
    from app.core.database import TaskRun

    headers = await admin(client)
    await enter(client, headers)
    monkeypatch.setattr(settings, "maintenance_jobs_enabled", True)
    created = await client.post(
        "/api/v1/maintenance/tasks",
        headers=headers,
        json={"name": "blocked", "action": action, "enabled": True, "cron": "0 3 * * *"},
    )
    assert created.status_code == 201
    response = await client.post(
        f"/api/v1/maintenance/tasks/{created.json()['id']}/run", headers=headers
    )
    assert response.status_code == 423
    async with maintenance_mode.Session() as db:
        assert await db.scalar(select(TaskRun)) is None


async def test_backup_pre_audit_failure_prevents_snapshot(
    client: httpx.AsyncClient, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    from sqlalchemy.exc import OperationalError
    from sqlalchemy.ext.asyncio import AsyncSession

    state = await enter(client, await admin(client))
    monkeypatch.setattr(settings, "maintenance_backup_directory", str(tmp_path))

    async def no_commit(self):
        raise OperationalError("private-query", {}, Exception("offline"))

    async def no_copy(*args, **kwargs):
        raise AssertionError("Aucune copie avant intention durable")

    monkeypatch.setattr(AsyncSession, "commit", no_commit)
    monkeypatch.setattr(maintenance_mode, "snapshot", no_copy)
    with pytest.raises(OperationalError):
        await maintenance_mode.backup(
            maintenance_mode.Confirmation(version=state["version"], confirm=True), User(id=1)
        )


async def test_repeated_cancellation_does_not_release_fd_early(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    root = tmp_path / "backups"
    root.mkdir(mode=0o700)
    started, draining, release, finished = (threading.Event() for _ in range(4))

    def copying(source, root_fd, cap, max_files, cancelled):
        started.set()
        cancelled.wait(5)
        draining.set()
        release.wait(5)
        os.fstat(root_fd)
        finished.set()
        raise TimeoutError()

    monkeypatch.setattr(sqlite_backup, "copy_database", copying)
    task = asyncio.create_task(sqlite_backup.snapshot("unused", str(root), 1048576, 7))
    await asyncio.to_thread(started.wait, 2)
    task.cancel()
    await asyncio.to_thread(draining.wait, 2)
    try:
        task.cancel()
        await asyncio.sleep(0)
        assert not task.done()
    finally:
        release.set()
    with pytest.raises(asyncio.CancelledError):
        await task
    assert finished.is_set()
