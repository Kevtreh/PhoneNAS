import os
import shutil
from datetime import UTC, datetime
from pathlib import Path

import pytest
from sqlalchemy import select

from app import backup_fs, nas_backups
from app.backup_config import BackupProfile
from app.core import auth
from app.core.config import Settings, settings
from app.core.database import NasBackupRun, User
from tests.conftest import legacy_user_fixture

REAL_RSYNC = shutil.which("rsync")


@pytest.fixture
async def backup_space(nas_space, monkeypatch: pytest.MonkeyPatch, tmp_path: Path):  # type: ignore[no-untyped-def]
    client, headers, root = nas_space
    await client.get("/api/v1/nas/entries", headers=headers, params={"root": "private"})
    source = root / "user-1" / "source"
    source.mkdir(mode=0o700)
    (source / "a.txt").write_bytes(b"valuable")
    (source / "empty").mkdir()
    store = tmp_path / "snapshots"
    store.mkdir(mode=0o700)
    monkeypatch.setattr(settings, "nas_backups_enabled", True)
    monkeypatch.setattr(settings, "nas_backup_directory", str(store))
    monkeypatch.setattr(
        settings,
        "nas_backup_profiles",
        (
            BackupProfile(
                name="daily",
                owner_id=1,
                root="private",
                path="source",
                cron="* * * * *",
                enabled=True,
            ),
        ),
    )
    # Fournisseur rsync simulé mais réellement exécuté dans un processus distinct.
    # Copie seulement le sous-ensemble flags constant, pas une preuve du paquet rsync réel.
    executable = tmp_path / "rsync"
    executable.write_text(
        '#!/usr/bin/python3\nimport os,shutil,sys\nassert sys.argv[1:8] == ["--recursive","--times","--checksum","--no-links","--safe-links","--no-devices","--no-specials"]\nassert sys.argv[-3] == "--"\nsrc,dst = sys.argv[-2:]\nfor name in os.listdir(src):\n p=os.path.join(src,name); q=os.path.join(dst,name)\n if os.path.isdir(p): shutil.copytree(p,q)\n else: shutil.copyfile(p,q)\n'  # noqa: E501
    )
    executable.chmod(0o700)
    monkeypatch.setattr(backup_fs.shutil, "which", lambda _: str(executable))
    yield client, headers, root, store, source


async def run(client, headers, **body):  # type: ignore[no-untyped-def]
    response = await client.post(
        "/api/v1/nas/backups/daily/run", headers=headers, json={"confirm": True, **body}
    )
    assert response.status_code == 200, response.text
    return response.json()


async def test_backup_verify_restore_sha256_and_reports(backup_space) -> None:  # type: ignore[no-untyped-def]
    client, headers, root, store, source = backup_space
    result = await run(client, headers)
    assert result["status"] == "ok" and result["bytes"] == 8
    snapshot = result["id"]
    assert (store / snapshot / "payload" / "a.txt").read_bytes() == b"valuable"
    assert "valuable" not in (store / snapshot / "manifest.json").read_text()
    result = await run(client, headers, operation="verify", snapshot=snapshot)
    assert result["status"] == "ok"
    (source / "a.txt").write_bytes(b"changed")
    result = await run(
        client, headers, operation="restore", snapshot=snapshot, destination="restored"
    )
    assert result["status"] == "ok"
    assert (root / "user-1" / "restored" / "a.txt").read_bytes() == b"valuable"
    assert (root / "user-1" / "restored" / "empty").is_dir()
    assert (
        await run(client, headers, operation="restore", snapshot=snapshot, destination="restored")
    )["status"] == "failed"
    reports = await client.get("/api/v1/nas/backups/runs", headers=headers)
    assert len(reports.json()) == 4
    assert str(store) not in reports.text and str(source) not in reports.text


async def test_snapshot_corrupt_refuses_verify_restore(backup_space) -> None:  # type: ignore[no-untyped-def]
    client, headers, root, store, _source = backup_space
    result = await run(client, headers)
    snapshot = result["id"]
    (store / snapshot / "payload" / "a.txt").write_bytes(b"corrupted")
    assert (await run(client, headers, operation="verify", snapshot=snapshot))["status"] == "failed"
    assert (
        await run(client, headers, operation="restore", snapshot=snapshot, destination="restored")
    )["status"] == "failed"
    assert not (root / "user-1" / "restored").exists()


async def test_scheduled_occurrence_durable_no_replay_and_recovery(backup_space) -> None:  # type: ignore[no-untyped-def]
    _client, _headers, _root, store, _source = backup_space
    now = datetime(2026, 11, 30, 3, 0, tzinfo=UTC)
    await nas_backups.tick(now)
    await nas_backups.tick(now)
    async with auth.Session() as db:
        rows = list(await db.scalars(select(NasBackupRun)))
        assert len(rows) == 1 and rows[0].status == "ok"
        rows[0].status = "running"
        await db.commit()
    await nas_backups.recover()
    await nas_backups.tick(now)
    async with auth.Session() as db:
        rows = list(await db.scalars(select(NasBackupRun)))
        assert len(rows) == 1 and rows[0].status == "interrupted"
    assert len(list(store.iterdir())) == 1


@pytest.mark.parametrize(
    "failure", ["missing", "symlink", "space", "budget", "changed", "quota", "off", "role"]
)
async def test_fail_closed_no_valid_snapshot_or_overwrite(
    backup_space, monkeypatch: pytest.MonkeyPatch, failure: str
) -> None:  # type: ignore[no-untyped-def]
    client, headers, root, store, source = backup_space
    if failure == "missing":
        monkeypatch.setattr(backup_fs.shutil, "which", lambda _: None)
    elif failure == "symlink":
        (source / "link").symlink_to("/etc/passwd")
    elif failure == "space":
        monkeypatch.setattr(settings, "nas_backup_max_snapshots", 1)
        (store / "occupied").mkdir()
    elif failure == "budget":
        monkeypatch.setattr(
            settings,
            "nas_backup_profiles",
            (BackupProfile(name="daily", owner_id=1, root="private", path="source", max_bytes=1),),
        )
    elif failure == "changed":
        original = backup_fs.copy

        async def change(src: int, dst: int, max_bytes: int) -> None:
            await original(src, dst, max_bytes)
            (source / "a.txt").write_bytes(b"changed-during-copy")

        monkeypatch.setattr(backup_fs, "copy", change)
    elif failure == "quota":
        snapshot = (await run(client, headers))["id"]
        monkeypatch.setattr(settings, "nas_user_quotas", {1: 1})
        assert (
            await run(
                client, headers, operation="restore", snapshot=snapshot, destination="restored"
            )
        )["status"] == "failed"
        assert not (root / "user-1" / "restored").exists()
        return
    elif failure == "off":
        monkeypatch.setattr(settings, "nas_backups_enabled", False)
        assert (
            await client.post(
                "/api/v1/nas/backups/daily/run", headers=headers, json={"confirm": True}
            )
        ).status_code == 403
        assert not list(store.iterdir())
        return
    else:
        async with auth.Session() as db:
            (await db.get(User, 1)).role = "reader"
            await db.commit()
        assert (
            await client.post(
                "/api/v1/nas/backups/daily/run", headers=headers, json={"confirm": True}
            )
        ).status_code == 403
        return
    result = await run(client, headers)
    assert result["status"] == "failed"
    async with auth.Session() as db:
        assert not list(await db.scalars(select(NasBackupRun).where(NasBackupRun.status == "ok")))


async def test_confirmation_profile_ownership_traversal_and_extraneous_options(
    backup_space,
) -> None:  # type: ignore[no-untyped-def]
    client, headers, _root, store, _source = backup_space
    assert (
        await client.post("/api/v1/nas/backups/daily/run", headers=headers, json={})
    ).status_code == 422
    assert (
        await client.post(
            "/api/v1/nas/backups/daily/run",
            headers=headers,
            json={"confirm": True, "command": "rm"},
        )
    ).status_code == 422
    assert (
        await client.post(
            "/api/v1/nas/backups/unknown/run", headers=headers, json={"confirm": True}
        )
    ).status_code == 404
    await legacy_user_fixture(
        headers=headers,
        json={
            "username": "backupoperator",
            "password": "backup-operator-password",
            "role": "operator",
        },
    )
    response = await client.post(
        "/api/v1/auth/login",
        json={"username": "backupoperator", "password": "backup-operator-password"},
    )
    other = {"Authorization": "Bearer " + response.json()["access_token"]}
    assert (
        await client.post("/api/v1/nas/backups/daily/run", headers=other, json={"confirm": True})
    ).status_code == 403
    assert (await client.get("/api/v1/nas/backups/runs", headers=other)).json() == []
    assert not list(store.iterdir())
    snapshot = (await run(client, headers))["id"]
    assert (
        await run(client, headers, operation="restore", snapshot=snapshot, destination="../escape")
    )["status"] == "failed"


def test_profile_and_destination_config_validation(tmp_path: Path) -> None:
    from pydantic import ValidationError

    for body in [{"path": "../etc"}, {"cron": "bad"}]:
        with pytest.raises(ValidationError):
            BackupProfile(name="daily", owner_id=1, root="private", **body)
    with pytest.raises(ValidationError):
        Settings(
            nas_roots={"private": str(tmp_path / "nas")},
            nas_backup_directory=str(tmp_path / "nas" / "backup"),
            _env_file=None,
        )


async def test_inventory_rejects_hardlink(backup_space) -> None:  # type: ignore[no-untyped-def]
    client, headers, _root, _store, source = backup_space
    os.link(source / "a.txt", source / "linked.txt")
    assert (await run(client, headers))["status"] == "failed"


async def test_j4_upload_share_backup_restore_download(
    backup_space, monkeypatch: pytest.MonkeyPatch
) -> None:  # type: ignore[no-untyped-def]
    from app import nas_shares

    client, headers, _root, _store, _source = backup_space
    monkeypatch.setattr(settings, "nas_shares_enabled", True)
    nas_shares.attempts.clear()
    nas_shares.global_attempts.clear()
    content = b"J4: sent, shared, backed up, restored"
    response = await client.post(
        "/api/v1/nas/uploads",
        headers=headers,
        json={"root": "private", "path": "source/j4.txt", "size": len(content)},
    )
    assert response.status_code == 201
    url = "/api/v1/nas/uploads/" + response.json()["id"]
    assert (
        await client.patch(url + "?offset=0", headers=headers, content=content)
    ).status_code == 200
    assert (await client.post(url + "/complete", headers=headers)).status_code == 200
    share = await client.post(
        "/api/v1/nas/shares",
        headers=headers,
        json={"root": "private", "path": "source/j4.txt", "confirm": True},
    )
    assert share.status_code == 201
    response = await client.post(
        "/api/v1/nas/shares/download", json={"token": share.json()["fragment"]}
    )
    assert response.status_code == 200 and response.content == content
    snapshot = await run(client, headers)
    assert snapshot["status"] == "ok"
    assert (
        await client.post(
            "/api/v1/nas/trash", headers=headers, json={"root": "private", "path": "source/j4.txt"}
        )
    ).status_code == 201
    assert (
        await run(
            client, headers, operation="restore", snapshot=snapshot["id"], destination="restored-j4"
        )
    )["status"] == "ok"
    response = await client.get(
        "/api/v1/nas/download",
        headers=headers,
        params={"root": "private", "path": "restored-j4/j4.txt"},
    )
    assert response.status_code == 200 and response.content == content


async def test_backup_cancelled_marked_interrupted(
    backup_space, monkeypatch: pytest.MonkeyPatch
) -> None:  # type: ignore[no-untyped-def]
    import asyncio

    _client, _headers, _root, store, _source = backup_space
    started = asyncio.Event()

    async def pause(source: int, target: int, maximum: int) -> None:
        started.set()
        await asyncio.Event().wait()

    monkeypatch.setattr(backup_fs, "copy", pause)
    task = asyncio.create_task(nas_backups.execute("daily", nas_backups.Command(confirm=True), 1))
    await asyncio.wait_for(started.wait(), 2)
    task.cancel()
    with pytest.raises(asyncio.CancelledError):
        await task
    async with auth.Session() as db:
        rows = list(await db.scalars(select(NasBackupRun)))
        assert len(rows) == 1 and rows[0].status == "interrupted"
    assert len(list(store.iterdir())) == 1  # conservé, jamais adopté ni détruit silencieusement
    assert not nas_backups.lock.locked()


@pytest.mark.skipif(
    REAL_RSYNC is None, reason="rsync réel absent : aucune compatibilité simulée en succès"
)
async def test_real_rsync_backup_verify_restore(
    backup_space, monkeypatch: pytest.MonkeyPatch
) -> None:  # type: ignore[no-untyped-def]
    client, headers, root, _store, _source = backup_space
    monkeypatch.setattr(backup_fs.shutil, "which", lambda _: REAL_RSYNC)
    saved = await run(client, headers)
    assert saved["status"] == "ok"
    assert (await run(client, headers, operation="verify", snapshot=saved["id"]))["status"] == "ok"
    assert (
        await run(
            client, headers, operation="restore", snapshot=saved["id"], destination="real-restored"
        )
    )["status"] == "ok"
    assert (root / "user-1" / "real-restored" / "a.txt").read_bytes() == b"valuable"


async def test_restore_quota_aggregates_all_roots(
    backup_space, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:  # type: ignore[no-untyped-def]
    client, headers, root, _store, _source = backup_space
    snapshot = (await run(client, headers))["id"]
    other = tmp_path / "second-root"
    other.mkdir(mode=0o700)
    (other / "user-1").mkdir(mode=0o700)
    (other / "user-1" / "consumes-quota").write_bytes(b"x" * 90)
    monkeypatch.setattr(settings, "nas_roots", {"private": str(root), "second": str(other)})
    monkeypatch.setattr(settings, "nas_user_quotas", {1: 100})
    assert (
        await run(client, headers, operation="restore", snapshot=snapshot, destination="restored")
    )["status"] == "failed"
    assert not (root / "user-1" / "restored").exists()
