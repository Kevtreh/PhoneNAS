import hashlib
from datetime import UTC, datetime, timedelta

import pytest
from sqlalchemy import select

from app import nas_shares
from app.core import auth
from app.core.config import settings
from app.core.database import NasShare, User
from tests.conftest import legacy_user_fixture


@pytest.fixture(autouse=True)
def admission_reset(monkeypatch: pytest.MonkeyPatch) -> None:
    from collections import OrderedDict, deque

    monkeypatch.setattr(nas_shares, "attempts", OrderedDict())
    monkeypatch.setattr(nas_shares, "global_attempts", deque())
    monkeypatch.setattr(nas_shares, "streams", 0)


async def create(nas_space, monkeypatch: pytest.MonkeyPatch, **kwargs):  # type: ignore[no-untyped-def]
    client, headers, root = nas_space
    monkeypatch.setattr(settings, "nas_shares_enabled", True)
    await client.get("/api/v1/nas/entries", headers=headers, params={"root": "private"})
    (root / "user-1" / "file.txt").write_bytes(b"private-data")
    response = await client.post(
        "/api/v1/nas/shares",
        headers=headers,
        json={
            "root": "private",
            "path": "file.txt",
            "expires_s": 3600,
            "max_downloads": 1,
            "confirm": True,
            **kwargs,
        },
    )
    assert response.status_code == 201
    return response.json()


async def test_share_hashed_token_counter_revocation_and_no_auth(
    nas_space, monkeypatch: pytest.MonkeyPatch
) -> None:  # type: ignore[no-untyped-def]
    client, headers, _root = nas_space
    result = await create(nas_space, monkeypatch)
    token = result["fragment"]
    async with auth.Session() as db:
        row = await db.get(NasShare, result["id"])
        assert row.token_hash == hashlib.sha256(token.encode()).hexdigest()
        assert token not in str(row.__dict__)
    response = await client.get("/api/v1/nas/shares", headers=headers)
    assert token not in response.text and "token_hash" not in response.text
    response = await client.post("/api/v1/nas/shares/download", json={"token": token})
    assert response.status_code == 200 and response.content == b"private-data"
    assert response.headers["cache-control"] == "no-store"
    assert response.headers["x-content-type-options"] == "nosniff"
    assert (
        await client.post("/api/v1/nas/shares/download", json={"token": token})
    ).status_code == 404
    assert nas_shares.streams == 0
    async with auth.Session() as db:
        assert (await db.get(NasShare, result["id"])).downloads == 1


async def test_password_argon2_and_limits(nas_space, monkeypatch: pytest.MonkeyPatch) -> None:  # type: ignore[no-untyped-def]
    client, _headers, _root = nas_space
    result = await create(nas_space, monkeypatch, password="a-long-share-password")
    async with auth.Session() as db:
        row = await db.get(NasShare, result["id"])
        assert row.password_hash.startswith("$argon2id$")
    for _ in range(5):
        response = await client.post(
            "/api/v1/nas/shares/download", json={"token": result["fragment"], "password": "wrong"}
        )
        assert response.status_code == 404
    assert (
        await client.post(
            "/api/v1/nas/shares/download",
            json={"token": result["fragment"], "password": "a-long-share-password"},
        )
    ).status_code == 429
    async with auth.Session() as db:
        assert (await db.get(NasShare, result["id"])).downloads == 0
    nas_shares.attempts.clear()
    response = await client.post(
        "/api/v1/nas/shares/download",
        json={"token": result["fragment"], "password": "a-long-share-password"},
    )
    assert response.status_code == 200


@pytest.mark.parametrize("change", ["revoked", "expired", "owner", "role", "file", "root", "off"])
async def test_share_rechecks_before_open(
    nas_space, monkeypatch: pytest.MonkeyPatch, change: str
) -> None:  # type: ignore[no-untyped-def]
    client, headers, root = nas_space
    result = await create(nas_space, monkeypatch)
    if change == "revoked":
        assert (
            await client.delete("/api/v1/nas/shares/" + result["id"], headers=headers)
        ).status_code == 200
    elif change in {"expired", "owner", "role"}:
        async with auth.Session() as db:
            if change == "expired":
                (await db.get(NasShare, result["id"])).expires_at = datetime.now(UTC) - timedelta(
                    seconds=1
                )
            elif change == "owner":
                (await db.get(User, 1)).is_active = False
            else:
                (await db.get(User, 1)).role = "reader"
            await db.commit()
    elif change == "file":
        (root / "user-1" / "file.txt").write_bytes(b"changed")
    elif change == "root":
        other = root.parent / "other"
        other.mkdir(mode=0o700)
        monkeypatch.setattr(settings, "nas_roots", {"private": str(other)})
    else:
        monkeypatch.setattr(settings, "nas_shares_enabled", False)
    response = await client.post("/api/v1/nas/shares/download", json={"token": result["fragment"]})
    assert response.status_code in {403, 404, 409}
    async with auth.Session() as db:
        assert (await db.get(NasShare, result["id"])).downloads == 0
    assert nas_shares.streams == 0


async def test_create_off_confirmation_and_reader_rbac(
    nas_space, monkeypatch: pytest.MonkeyPatch
) -> None:  # type: ignore[no-untyped-def]
    client, headers, _root = nas_space
    body = {"root": "private", "path": "file.txt", "confirm": True}
    monkeypatch.setattr(settings, "nas_shares_enabled", False)
    assert (await client.post("/api/v1/nas/shares", headers=headers, json=body)).status_code == 403
    monkeypatch.setattr(settings, "nas_shares_enabled", True)
    body["confirm"] = False
    assert (await client.post("/api/v1/nas/shares", headers=headers, json=body)).status_code == 422
    await legacy_user_fixture(
        headers=headers,
        json={"username": "reader", "password": "a-long-reader-password", "role": "reader"},
    )
    response = await client.post(
        "/api/v1/auth/login", json={"username": "reader", "password": "a-long-reader-password"}
    )
    reader = {"Authorization": "Bearer " + response.json()["access_token"]}
    assert (await client.get("/api/v1/nas/shares", headers=reader)).status_code == 403
    assert (await client.post("/api/v1/nas/shares", headers=reader, json=body)).status_code == 403
    assert (await client.get("/api/v1/nas/shares")).status_code == 401


async def test_share_count_reserved_before_response_and_audit_failure(
    nas_space, monkeypatch: pytest.MonkeyPatch
) -> None:  # type: ignore[no-untyped-def]
    from sqlalchemy.ext.asyncio import AsyncSession

    client, _headers, _root = nas_space
    result = await create(nas_space, monkeypatch)
    original = AsyncSession.commit

    async def fail(db: AsyncSession) -> None:
        if any(isinstance(row, NasShare) and row.downloads > 0 for row in db.dirty):
            raise RuntimeError("storage failure before response")
        await original(db)

    monkeypatch.setattr(AsyncSession, "commit", fail)
    with pytest.raises(RuntimeError):
        await client.post("/api/v1/nas/shares/download", json={"token": result["fragment"]})
    assert nas_shares.streams == 0
    monkeypatch.setattr(AsyncSession, "commit", original)
    async with auth.Session() as db:
        assert (await db.get(NasShare, result["id"])).downloads == 0
        assert len(list(await db.scalars(select(NasShare)))) == 1


async def test_last_download_concurrent_and_foreign_revoke(
    nas_space, monkeypatch: pytest.MonkeyPatch
) -> None:  # type: ignore[no-untyped-def]
    import asyncio

    client, headers, _root = nas_space
    result = await create(nas_space, monkeypatch)
    responses = await asyncio.gather(
        *(
            client.post("/api/v1/nas/shares/download", json={"token": result["fragment"]})
            for _ in range(2)
        )
    )
    assert sorted(response.status_code for response in responses) == [200, 404]
    await legacy_user_fixture(
        headers=headers,
        json={"username": "other", "password": "other-operator-password", "role": "operator"},
    )
    response = await client.post(
        "/api/v1/auth/login", json={"username": "other", "password": "other-operator-password"}
    )
    other = {"Authorization": "Bearer " + response.json()["access_token"]}
    assert (
        await client.delete("/api/v1/nas/shares/" + result["id"], headers=other)
    ).status_code == 404
    monkeypatch.setattr(settings, "nas_shares_enabled", False)
    assert (
        await client.delete("/api/v1/nas/shares/" + result["id"], headers=headers)
    ).status_code == 200


async def test_share_active_cap_and_unknown_token(
    nas_space, monkeypatch: pytest.MonkeyPatch
) -> None:  # type: ignore[no-untyped-def]
    client, headers, _root = nas_space
    for _ in range(8):
        await create(nas_space, monkeypatch)
    assert (
        await client.post(
            "/api/v1/nas/shares",
            headers=headers,
            json={"root": "private", "path": "file.txt", "confirm": True},
        )
    ).status_code == 409
    response = await client.post("/api/v1/nas/shares/download", json={"token": "A" * 43})
    assert response.status_code == 404
    assert nas_shares.streams == 0
