import asyncio
import hashlib
import json
import os
import subprocess
import sys
from datetime import UTC, datetime, timedelta
from pathlib import Path

import httpx
import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from app import nas, nas_uploads
from app.core import auth
from app.core.config import settings
from app.core.database import NasUpload
from tests.conftest import legacy_user_fixture


async def start(client: httpx.AsyncClient, headers: dict[str, str], size: int = 6) -> str:
    result = await client.post(
        "/api/v1/nas/uploads",
        headers=headers,
        json={"root": "private", "path": "file.txt", "size": size},
    )
    assert result.status_code == 201
    return result.json()["id"]


async def test_real_new_process_reads_offset_and_resumes(nas_space) -> None:  # type: ignore[no-untyped-def]
    client, headers, root = nas_space
    token = await start(client, headers)
    url = "/api/v1/nas/uploads/" + token
    assert (await client.patch(url + "?offset=0", headers=headers, content=b"abc")).json()[
        "offset"
    ] == 3
    # Aucun état RAM/FD hérité : un nouveau processus Python ouvre sa propre connexion SQLite.
    script = """
import asyncio
from app.core.database import Session, User
from app.nas_uploads import state, chunk
class Incoming:
    async def stream(self):
        yield b'def'
async def main():
    from app.maintenance_mode import load
    from app.power import load_policy
    await load()
    await load_policy()
    async with Session() as db:
        actor = await db.get(User, 1)
    saved = await state(TOKEN, actor)
    assert saved['offset'] == 3
    assert (await chunk(TOKEN, actor, Incoming(), offset=3))['offset'] == 6
asyncio.run(main())
""".replace("TOKEN", repr(token))
    environment = {
        **os.environ,
        "PHONENAS_DATABASE_URL": f"sqlite+aiosqlite:///{root.parent}/test.db",
        "PHONENAS_NAS_ENABLED": "true",
        "PHONENAS_NAS_ROOTS": json.dumps({"private": str(root)}),
    }
    result = await asyncio.to_thread(
        subprocess.run,
        [sys.executable, "-c", script],
        cwd=Path(__file__).parents[1],
        env=environment,
        capture_output=True,
        timeout=20,
        check=False,
    )
    assert result.returncode == 0, result.stderr.decode()
    assert (await client.get(url, headers=headers)).json()["offset"] == 6
    assert (await client.post(url + "/complete", headers=headers)).status_code == 200
    assert (root / "user-1" / "file.txt").read_bytes() == b"abcdef"


async def test_fsync_tail_without_commit_is_not_acknowledged(
    nas_space, monkeypatch: pytest.MonkeyPatch
) -> None:  # type: ignore[no-untyped-def]
    client, headers, root = nas_space
    token = await start(client, headers)
    url = "/api/v1/nas/uploads/" + token
    original = AsyncSession.commit

    async def crash(db: AsyncSession) -> None:
        if any(isinstance(row, NasUpload) and row.offset == 3 for row in db.dirty):
            raise RuntimeError("simulated interruption after fsync")
        await original(db)

    monkeypatch.setattr(AsyncSession, "commit", crash)
    with pytest.raises(RuntimeError):
        await client.patch(url + "?offset=0", headers=headers, content=b"old")
    monkeypatch.setattr(AsyncSession, "commit", original)
    assert (root / "user-1" / (".upload-" + token)).read_bytes() == b"old"
    assert (await client.get(url, headers=headers)).json()["offset"] == 0
    assert (await client.patch(url + "?offset=0", headers=headers, content=b"new123")).json()[
        "offset"
    ] == 6
    await client.post(url + "/complete", headers=headers)
    assert (root / "user-1" / "file.txt").read_bytes() == b"new123"


async def test_replacement_and_root_change_fail_closed(
    nas_space, monkeypatch: pytest.MonkeyPatch
) -> None:  # type: ignore[no-untyped-def]
    client, headers, root = nas_space
    token = await start(client, headers)
    url = "/api/v1/nas/uploads/" + token
    saved = root / "user-1" / (".upload-" + token)
    saved.rename(saved.with_name("original"))
    saved.write_bytes(b"")
    assert (await client.get(url, headers=headers)).status_code == 409
    assert (
        await client.patch(url + "?offset=0", headers=headers, content=b"abc")
    ).status_code == 409
    assert (await client.delete(url, headers=headers)).status_code == 409
    assert saved.exists()
    other = root.parent / "other"
    other.mkdir(mode=0o700)
    monkeypatch.setattr(settings, "nas_roots", {"private": str(other)})
    assert (await client.get(url, headers=headers)).status_code == 409


async def test_prefix_check_resume_and_durable_limits(nas_space) -> None:  # type: ignore[no-untyped-def]
    client, headers, _root = nas_space
    token = await start(client, headers)
    url = "/api/v1/nas/uploads/" + token
    await client.patch(url + "?offset=0", headers=headers, content=b"abc")
    assert (
        await client.post(
            url + "/verify",
            headers=headers,
            json={"offset": 3, "sha256": hashlib.sha256(b"abc").hexdigest()},
        )
    ).status_code == 200
    assert (
        await client.post(
            url + "/verify",
            headers=headers,
            json={"offset": 3, "sha256": hashlib.sha256(b"bad").hexdigest()},
        )
    ).status_code == 409
    assert (
        await client.post(
            url + "/verify",
            headers=headers,
            json={"offset": 0, "sha256": hashlib.sha256(b"").hexdigest()},
        )
    ).status_code == 409
    assert (
        await client.post(
            "/api/v1/nas/uploads",
            headers=headers,
            json={"root": "private", "path": "other", "size": 1},
        )
    ).status_code == 409
    rows = (await client.get("/api/v1/nas/uploads", headers=headers)).json()
    assert rows[0]["id"] == token and rows[0]["offset"] == 3
    async with auth.Session() as db:
        row = await db.get(NasUpload, token)
        row.expires_at = datetime.now(UTC) - timedelta(seconds=1)
        await db.commit()
    assert (await client.get(url, headers=headers)).status_code == 410
    assert (await client.delete(url, headers=headers)).status_code == 200
    assert (await client.get("/api/v1/nas/uploads", headers=headers)).json() == []


async def test_publication_crash_reconciles_without_replay(
    nas_space, monkeypatch: pytest.MonkeyPatch
) -> None:  # type: ignore[no-untyped-def]
    client, headers, root = nas_space
    token = await start(client, headers, 3)
    url = "/api/v1/nas/uploads/" + token
    await client.patch(url + "?offset=0", headers=headers, content=b"abc")
    original = AsyncSession.commit

    async def crash(db: AsyncSession) -> None:
        if any(isinstance(row, NasUpload) and row.status == "completed" for row in db.dirty):
            raise RuntimeError("lost commit after rename")
        await original(db)

    monkeypatch.setattr(AsyncSession, "commit", crash)
    with pytest.raises(RuntimeError):
        await client.post(url + "/complete", headers=headers)
    monkeypatch.setattr(AsyncSession, "commit", original)
    assert (root / "user-1" / "file.txt").read_bytes() == b"abc"
    assert (await client.get(url, headers=headers)).json()["status"] == "publishing"
    assert (await client.post(url + "/complete", headers=headers)).status_code == 409
    assert (
        await client.post(url + "/reconcile", headers=headers, json={"confirm": False})
    ).status_code == 422
    result = await client.post(url + "/reconcile", headers=headers, json={"confirm": True})
    assert result.status_code == 200 and result.json()["status"] == "completed"
    assert (await client.post(url + "/complete", headers=headers)).status_code == 200


async def test_cancel_crash_reconcile_no_double_unlink(
    nas_space, monkeypatch: pytest.MonkeyPatch
) -> None:  # type: ignore[no-untyped-def]
    client, headers, _root = nas_space
    token = await start(client, headers)
    url = "/api/v1/nas/uploads/" + token
    original = AsyncSession.commit

    async def crash(db: AsyncSession) -> None:
        if any(isinstance(row, NasUpload) and row.status == "cancelled" for row in db.dirty):
            raise RuntimeError("lost cancellation acknowledgement")
        await original(db)

    monkeypatch.setattr(AsyncSession, "commit", crash)
    with pytest.raises(RuntimeError):
        await client.delete(url, headers=headers)
    monkeypatch.setattr(AsyncSession, "commit", original)
    assert (await client.delete(url, headers=headers)).status_code == 409
    result = await client.post(url + "/reconcile", headers=headers, json={"confirm": True})
    assert result.json()["status"] == "cancelled"
    assert (await client.delete(url, headers=headers)).status_code == 200


async def test_durable_upload_rbac_and_owner_revalidation(
    nas_space, monkeypatch: pytest.MonkeyPatch
) -> None:  # type: ignore[no-untyped-def]
    client, headers, _root = nas_space
    token = await start(client, headers)
    url = "/api/v1/nas/uploads/" + token
    assert (await client.get("/api/v1/nas/uploads")).status_code == 401
    response = await legacy_user_fixture(
        headers=headers,
        json={"username": "other", "password": "other-operator-password", "role": "operator"},
    )
    assert response.status_code == 201
    response = await client.post(
        "/api/v1/auth/login", json={"username": "other", "password": "other-operator-password"}
    )
    other = {"Authorization": "Bearer " + response.json()["access_token"]}
    assert (await client.get("/api/v1/nas/uploads", headers=other)).json() == []
    for method, suffix, extra in [
        ("get", "", {}),
        ("delete", "", {}),
        ("patch", "?offset=0", {"content": b"abc"}),
        ("post", "/reconcile", {"json": {"confirm": True}}),
    ]:
        assert (
            await getattr(client, method)(url + suffix, headers=other, **extra)
        ).status_code == 404

    async def revoked(*args: object) -> None:
        from fastapi import HTTPException

        raise HTTPException(403, "Droits révoqués")

    monkeypatch.setattr(nas, "audit", revoked)
    assert (
        await client.patch(url + "?offset=0", headers=headers, content=b"abc")
    ).status_code == 403
    assert (await client.get(url, headers=headers)).json()["offset"] == 0


async def test_creation_intent_adoption_and_missing_creation(nas_space) -> None:  # type: ignore[no-untyped-def]
    client, headers, root = nas_space
    token = await start(client, headers)
    url = "/api/v1/nas/uploads/" + token
    async with auth.Session() as db:
        row = await db.get(NasUpload, token)
        row.status, row.device, row.inode = "creating", None, None
        await db.commit()
    # Ne pas supprimer un fichier tant que son identité n'est pas adoptée explicitement.
    assert (await client.delete(url, headers=headers)).status_code == 409
    response = await client.post(url + "/reconcile", headers=headers, json={"confirm": True})
    assert response.json()["status"] == "active"
    assert (await client.delete(url, headers=headers)).status_code == 200
    token = await start(client, headers)
    url = "/api/v1/nas/uploads/" + token
    async with auth.Session() as db:
        row = await db.get(NasUpload, token)
        row.status, row.device, row.inode = "creating", None, None
        await db.commit()
    (root / "user-1" / (".upload-" + token)).unlink()
    response = await client.post(url + "/reconcile", headers=headers, json={"confirm": True})
    assert response.json()["status"] == "cancelled"


async def test_reconcile_refuses_replaced_destination(nas_space) -> None:  # type: ignore[no-untyped-def]
    client, headers, root = nas_space
    token = await start(client, headers, 3)
    url = "/api/v1/nas/uploads/" + token
    await client.patch(url + "?offset=0", headers=headers, content=b"abc")
    await client.post(url + "/complete", headers=headers)
    async with auth.Session() as db:
        row = await db.get(NasUpload, token)
        row.status = "publishing"
        await db.commit()
    dest = root / "user-1" / "file.txt"
    dest.rename(dest.with_name("original"))
    dest.write_bytes(b"xxx")
    assert (
        await client.post(url + "/reconcile", headers=headers, json={"confirm": True})
    ).status_code == 409
    assert dest.read_bytes() == b"xxx"


async def test_quota_lowered_during_upload_and_no_body_slots_leak(
    nas_space, monkeypatch: pytest.MonkeyPatch
) -> None:  # type: ignore[no-untyped-def]
    client, headers, root = nas_space
    token = await start(client, headers)
    url = "/api/v1/nas/uploads/" + token
    monkeypatch.setattr(settings, "nas_default_quota_bytes", 2)
    assert (
        await client.patch(url + "?offset=0", headers=headers, content=b"abc")
    ).status_code == 413
    assert (root / "user-1" / (".upload-" + token)).stat().st_size == 0
    assert not nas_uploads.slots.locked()


@pytest.mark.parametrize(
    ("header", "code", "expected"),
    [
        ("bytes=-2", 206, b"ef"),
        ("bytes=-100", 206, b"abcdef"),
        ("bytes=2-", 206, b"cdef"),
        ("bytes=-0", 416, None),
        ("bytes=-", 416, None),
        ("bytes=0-1,3-4", 416, None),
    ],
)
async def test_suffix_range_and_head(
    nas_space, header: str, code: int, expected: bytes | None
) -> None:  # type: ignore[no-untyped-def]
    client, headers, _root = nas_space
    token = await start(client, headers)
    url = "/api/v1/nas/uploads/" + token
    await client.patch(url + "?offset=0", headers=headers, content=b"abcdef")
    await client.post(url + "/complete", headers=headers)
    query = {"root": "private", "path": "file.txt"}
    response = await client.get(
        "/api/v1/nas/download", params=query, headers={**headers, "Range": header}
    )
    assert response.status_code == code
    if expected is not None:
        assert response.content == expected
    response = await client.head("/api/v1/nas/download", params=query, headers=headers)
    assert response.status_code == 200 and response.content == b""
    assert response.headers["content-length"] == "6"
