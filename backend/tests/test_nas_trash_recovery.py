from datetime import UTC, datetime, timedelta

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from app import nas, nas_fs
from app.core import auth
from app.core.database import NasTrash


async def prepare(nas_space):  # type: ignore[no-untyped-def]
    client, headers, root = nas_space
    await client.get("/api/v1/nas/entries", headers=headers, params={"root": "private"})
    (root / "user-1" / "file.txt").write_bytes(b"precious")
    return client, headers, root


@pytest.mark.parametrize("phase", ["trash", "restore"])
async def test_crash_after_rename_reconciles_without_replay(
    nas_space, monkeypatch: pytest.MonkeyPatch, phase: str
) -> None:  # type: ignore[no-untyped-def]
    from sqlalchemy import select

    client, headers, root = await prepare(nas_space)
    original = AsyncSession.commit

    async def fail(db: AsyncSession) -> None:
        if any(
            isinstance(row, NasTrash)
            and row.status == ("trashed" if phase == "trash" else "restored")
            for row in db.dirty
        ):
            raise RuntimeError("commit after filesystem rename failed")
        await original(db)

    if phase == "restore":
        result = await client.post(
            "/api/v1/nas/trash", headers=headers, json={"root": "private", "path": "file.txt"}
        )
        token = result.json()["id"]
    monkeypatch.setattr(AsyncSession, "commit", fail)
    with pytest.raises(RuntimeError):
        if phase == "trash":
            await client.post(
                "/api/v1/nas/trash", headers=headers, json={"root": "private", "path": "file.txt"}
            )
        else:
            await client.post("/api/v1/nas/trash/" + token + "/restore", headers=headers)
    monkeypatch.setattr(AsyncSession, "commit", original)
    async with auth.Session() as db:
        row = await db.scalar(select(NasTrash))
        token = row.id
        assert row.status == ("pending" if phase == "trash" else "restoring")

    def no_replay(*args, **kwargs):  # type: ignore[no-untyped-def]
        raise AssertionError("reconciliation must not rename/unlink")

    monkeypatch.setattr(nas_fs, "rename_no_replace", no_replay)
    monkeypatch.setattr(nas_fs, "remove_tree", no_replay)
    url = "/api/v1/nas/trash/" + token + "/reconcile"
    assert (await client.post(url, headers=headers, json={"confirm": False})).status_code == 422
    result = await client.post(url, headers=headers, json={"confirm": True})
    assert result.status_code == 200
    assert result.json()["status"] == ("trashed" if phase == "trash" else "restored")
    item = root / "user-1" / (".trash-" + token if phase == "trash" else "file.txt")
    assert item.read_bytes() == b"precious"


async def test_trash_failed_rename_cancelled_without_effect(
    nas_space, monkeypatch: pytest.MonkeyPatch
) -> None:  # type: ignore[no-untyped-def]
    from sqlalchemy import select

    client, headers, root = await prepare(nas_space)

    def fail(*args, **kwargs):  # type: ignore[no-untyped-def]
        raise OSError("rename failed")

    monkeypatch.setattr(nas_fs, "rename_no_replace", fail)
    assert (
        await client.post(
            "/api/v1/nas/trash", headers=headers, json={"root": "private", "path": "file.txt"}
        )
    ).status_code == 409
    async with auth.Session() as db:
        token = (await db.scalar(select(NasTrash))).id
    response = await client.post(
        "/api/v1/nas/trash/" + token + "/reconcile", headers=headers, json={"confirm": True}
    )
    assert response.json()["status"] == "cancelled"
    assert (root / "user-1" / "file.txt").read_bytes() == b"precious"


@pytest.mark.parametrize("change", ["object", "root", "legacy"])
async def test_purge_and_restore_fail_closed_on_identity_change(
    nas_space, monkeypatch: pytest.MonkeyPatch, change: str
) -> None:  # type: ignore[no-untyped-def]
    from app.core.config import settings

    client, headers, root = await prepare(nas_space)
    token = (
        await client.post(
            "/api/v1/nas/trash", headers=headers, json={"root": "private", "path": "file.txt"}
        )
    ).json()["id"]
    item = root / "user-1" / (".trash-" + token)
    if change == "object":
        item.rename(item.with_name("retained-original"))
        item.write_bytes(b"not-trash")
    elif change == "root":
        other = root.parent / "new-root"
        other.mkdir(mode=0o700)
        (other / "user-1").mkdir(mode=0o700)
        item = other / "user-1" / (".trash-" + token)
        item.write_bytes(b"not-trash")
        monkeypatch.setattr(settings, "nas_roots", {"private": str(other)})
    async with auth.Session() as db:
        row = await db.get(NasTrash, token)
        row.created_at = datetime.now(UTC) - timedelta(days=40)
        if change == "legacy":
            row.fingerprint = ""
        await db.commit()
    assert (
        await client.post("/api/v1/nas/trash/" + token + "/restore", headers=headers)
    ).status_code == 409
    await nas.purge_trash()
    assert item.exists()
    async with auth.Session() as db:
        row = await db.get(NasTrash, token)
        assert row.status == ("trashed" if change == "legacy" else "unknown")


async def test_partial_purge_never_rearmed_or_declared_success(
    nas_space, monkeypatch: pytest.MonkeyPatch
) -> None:  # type: ignore[no-untyped-def]
    client, headers, root = await prepare(nas_space)
    token = (
        await client.post(
            "/api/v1/nas/trash", headers=headers, json={"root": "private", "path": "file.txt"}
        )
    ).json()["id"]
    async with auth.Session() as db:
        row = await db.get(NasTrash, token)
        row.status = "purging"
        await db.commit()
    result = await client.post(
        "/api/v1/nas/trash/" + token + "/reconcile", headers=headers, json={"confirm": True}
    )
    assert result.json()["status"] == "unknown"
    await nas.purge_trash()
    assert (root / "user-1" / (".trash-" + token)).read_bytes() == b"precious"
