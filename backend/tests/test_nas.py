import os
from pathlib import Path

import pytest
from pydantic import ValidationError

from app import nas, nas_fs
from app.core.config import Settings, settings
from tests.conftest import legacy_user_fixture


@pytest.mark.parametrize(
    "path",
    [
        "/etc/passwd",
        "../x",
        "a/../b",
        "a//b",
        "a/./b",
        "a\\b",
        ".hidden",
        "a\x00",
        "a%2fb",
        "a:b",
        "a/",
        "x/" * 17 + "z",
    ],
)
def test_path_rejects_ambiguity(path: str) -> None:
    with pytest.raises(ValueError):
        nas_fs.parts(path)


def test_walk_symlink_hardlink_and_permissions(tmp_path: Path) -> None:
    root = tmp_path / "private"
    root.mkdir(mode=0o700)
    with nas_fs.directory(str(root), 1) as fd:
        os.symlink(str(tmp_path), "escape", dir_fd=fd)
        with pytest.raises(OSError), nas_fs.directory(str(root), 1, "escape"):
            pass
        (root / "user-1" / "file").write_bytes(b"test")
        os.link(root / "user-1" / "file", root / "user-1" / "linked")
        with pytest.raises(ValueError):
            nas_fs.regular(fd, "file")
        with pytest.raises(ValueError):
            nas_fs.usage(fd)
    root.chmod(0o755)
    with pytest.raises(ValueError), nas_fs.directory(str(root), 1):
        pass


async def test_upload_resume_range_no_overwrite_and_audit(nas_space) -> None:  # type: ignore[no-untyped-def]
    client, headers, root = nas_space
    response = await client.post(
        "/api/v1/nas/folders", headers=headers, json={"root": "private", "path": "docs"}
    )
    assert response.status_code == 201
    body = {"root": "private", "path": "docs/a.txt", "size": 6}
    response = await client.post("/api/v1/nas/uploads", headers=headers, json=body)
    assert response.status_code == 201
    token = response.json()["id"]
    url = "/api/v1/nas/uploads/" + token
    assert (await client.patch(url + "?offset=0", headers=headers, content=b"abc")).json()[
        "offset"
    ] == 3
    assert (
        await client.patch(url + "?offset=0", headers=headers, content=b"abc")
    ).status_code == 409
    assert (await client.get(url, headers=headers)).json()["offset"] == 3
    assert (await client.post(url + "/complete", headers=headers)).status_code == 409
    assert (await client.patch(url + "?offset=3", headers=headers, content=b"def")).json()[
        "offset"
    ] == 6
    assert (await client.post(url + "/complete", headers=headers)).status_code == 200
    query = {"root": "private", "path": "docs/a.txt"}
    response = await client.get(
        "/api/v1/nas/download", params=query, headers={**headers, "Range": "bytes=2-4"}
    )
    assert response.status_code == 206 and response.content == b"cde"
    assert response.headers["content-range"] == "bytes 2-4/6"
    response = await client.get(
        "/api/v1/nas/download", params=query, headers={**headers, "Range": "bytes=99-"}
    )
    assert response.status_code == 416
    response = await client.get(
        "/api/v1/nas/entries", params={"root": "private", "path": "docs"}, headers=headers
    )
    assert response.json()["items"] == [{"name": "a.txt", "kind": "file", "bytes": 6}]
    response = await client.post("/api/v1/nas/uploads", headers=headers, json=body)
    url = "/api/v1/nas/uploads/" + response.json()["id"]
    await client.patch(url + "?offset=0", headers=headers, content=b"XXXXXX")
    assert (await client.post(url + "/complete", headers=headers)).status_code == 409
    assert (root / "user-1" / "docs" / "a.txt").read_bytes() == b"abcdef"
    await client.delete(url, headers=headers)
    from sqlalchemy import select

    from app.core import auth
    from app.core.database import Audit

    async with auth.Session() as db:
        audits = list(await db.scalars(select(Audit).where(Audit.action == "nas.upload")))
        assert any(row.status == "ok" for row in audits)
        assert all(row.target == "nas:private" for row in audits)


async def test_limits_isolation_move_and_off(nas_space, monkeypatch: pytest.MonkeyPatch) -> None:  # type: ignore[no-untyped-def]
    client, headers, root = nas_space
    assert (await client.get("/api/v1/nas/roots")).status_code == 401
    monkeypatch.setattr(settings, "nas_default_quota_bytes", 3)
    response = await client.post(
        "/api/v1/nas/uploads", headers=headers, json={"root": "private", "path": "large", "size": 4}
    )
    assert response.status_code == 413
    monkeypatch.setattr(settings, "nas_default_quota_bytes", 100)
    (root / "user-1" / "secret").write_bytes(b"123")
    response = await client.post(
        "/api/v1/nas/move",
        headers=headers,
        json={"root": "private", "path": "secret", "destination": "new"},
    )
    assert response.status_code == 200
    assert not (root / "user-1" / "secret").exists()
    response = await legacy_user_fixture(
        headers=headers,
        json={"username": "reader", "password": "a-long-reader-password", "role": "reader"},
    )
    assert response.status_code == 201
    response = await client.post(
        "/api/v1/auth/login", json={"username": "reader", "password": "a-long-reader-password"}
    )
    reader = {"Authorization": "Bearer " + response.json()["access_token"]}
    assert (
        await client.get("/api/v1/nas/entries", params={"root": "private"}, headers=reader)
    ).json()["items"] == []
    assert (
        await client.post(
            "/api/v1/nas/folders", headers=reader, json={"root": "private", "path": "bad"}
        )
    ).status_code == 403
    assert (
        await client.get(
            "/api/v1/nas/download", headers=reader, params={"root": "private", "path": "new"}
        )
    ).status_code == 409
    monkeypatch.setattr(settings, "nas_enabled", False)
    assert (
        await client.get("/api/v1/nas/entries", params={"root": "private"}, headers=headers)
    ).status_code == 403


def test_nas_config_protected_overlap_and_quota(tmp_path: Path) -> None:
    with pytest.raises(ValidationError):
        Settings(nas_roots={"bad": str(Path.home())})
    with pytest.raises(ValidationError):
        Settings(nas_roots={"a": str(tmp_path), "b": str(tmp_path / "sub")})
    with pytest.raises(ValidationError):
        Settings(nas_user_quotas={1: -1})


async def test_trash_restore_conflict_retention_and_quota(
    nas_space, monkeypatch: pytest.MonkeyPatch
) -> None:  # type: ignore[no-untyped-def]
    from datetime import UTC, datetime, timedelta

    from app.core import auth
    from app.core.database import NasTrash

    client, headers, root = nas_space
    await client.get("/api/v1/nas/entries", params={"root": "private"}, headers=headers)
    original = root / "user-1" / "keep.txt"
    original.write_bytes(b"keep")
    response = await client.post(
        "/api/v1/nas/trash", headers=headers, json={"root": "private", "path": "keep.txt"}
    )
    assert response.status_code == 201
    token = response.json()["id"]
    assert not original.exists()
    assert (await client.get("/api/v1/nas/trash", headers=headers)).json()[0]["status"] == "trashed"
    original.write_bytes(b"new")
    response = await client.post(f"/api/v1/nas/trash/{token}/restore", headers=headers)
    assert response.status_code == 409
    assert original.read_bytes() == b"new"
    original.unlink()
    assert (
        await client.post(f"/api/v1/nas/trash/{token}/restore", headers=headers)
    ).status_code == 200
    assert original.read_bytes() == b"keep"
    token = (
        await client.post(
            "/api/v1/nas/trash", headers=headers, json={"root": "private", "path": "keep.txt"}
        )
    ).json()["id"]
    monkeypatch.setattr(settings, "nas_default_quota_bytes", 4)
    assert (
        await client.post(
            "/api/v1/nas/uploads",
            headers=headers,
            json={"root": "private", "path": "more", "size": 1},
        )
    ).status_code == 413
    await nas.purge_trash()
    assert (root / "user-1" / (".trash-" + token)).exists()
    async with auth.Session() as db:
        row = await db.get(NasTrash, token)
        row.created_at = datetime.now(UTC) - timedelta(days=31)
        await db.commit()
    await nas.purge_trash()
    assert not (root / "user-1" / (".trash-" + token)).exists()
    async with auth.Session() as db:
        assert (await db.get(NasTrash, token)).status == "purged"


async def test_upload_rejects_oversize_block_and_ownership(nas_space) -> None:  # type: ignore[no-untyped-def]
    client, headers, root = nas_space
    token = (
        await client.post(
            "/api/v1/nas/uploads", headers=headers, json={"root": "private", "path": "a", "size": 2}
        )
    ).json()["id"]
    url = "/api/v1/nas/uploads/" + token
    assert (
        await client.patch(url + "?offset=0", headers=headers, content=b"x" * 1048577)
    ).status_code == 413
    assert (
        await client.patch(url + "?offset=0", headers=headers, content=b"xxx")
    ).status_code == 413
    assert (await client.get(url, headers=headers)).json()["offset"] == 0
    assert (await client.delete(url, headers=headers)).status_code == 200
    assert not list((root / "user-1").glob(".upload-*"))


async def test_nas_audit_failure_no_effect(nas_space, monkeypatch: pytest.MonkeyPatch) -> None:  # type: ignore[no-untyped-def]
    client, headers, root = nas_space

    async def fail(*args: object) -> None:
        from fastapi import HTTPException

        raise HTTPException(503, "Audit indisponible")

    monkeypatch.setattr(nas, "audit", fail)
    response = await client.post(
        "/api/v1/nas/folders", headers=headers, json={"root": "private", "path": "blocked"}
    )
    assert response.status_code == 503
    assert not (root / "user-1" / "blocked").exists()


async def test_folder_move_trash_restore_and_purge(nas_space) -> None:  # type: ignore[no-untyped-def]
    client, headers, root = nas_space
    for path in ("folder", "folder/sub"):
        assert (
            await client.post(
                "/api/v1/nas/folders", headers=headers, json={"root": "private", "path": path}
            )
        ).status_code == 201
    (root / "user-1" / "folder" / "sub" / "data").write_bytes(b"safe")
    assert (
        await client.post(
            "/api/v1/nas/move",
            headers=headers,
            json={"root": "private", "path": "folder", "destination": "renamed"},
        )
    ).status_code == 200
    assert (root / "user-1" / "renamed" / "sub" / "data").read_bytes() == b"safe"
    token = (
        await client.post(
            "/api/v1/nas/trash", headers=headers, json={"root": "private", "path": "renamed"}
        )
    ).json()["id"]
    assert not (root / "user-1" / "renamed").exists()
    assert (
        await client.post(f"/api/v1/nas/trash/{token}/restore", headers=headers)
    ).status_code == 200
    assert (root / "user-1" / "renamed" / "sub" / "data").read_bytes() == b"safe"
    from datetime import UTC, datetime, timedelta

    from app.core import auth
    from app.core.database import NasTrash

    token = (
        await client.post(
            "/api/v1/nas/trash", headers=headers, json={"root": "private", "path": "renamed"}
        )
    ).json()["id"]
    async with auth.Session() as db:
        row = await db.get(NasTrash, token)
        row.created_at = datetime.now(UTC) - timedelta(days=31)
        await db.commit()
    await nas.purge_trash()
    assert not (root / "user-1" / (".trash-" + token)).exists()


async def test_previews_text_not_html_and_binary_refused(nas_space) -> None:  # type: ignore[no-untyped-def]
    client, headers, root = nas_space
    await client.get("/api/v1/nas/entries", headers=headers, params={"root": "private"})
    home = root / "user-1"
    (home / "html").write_text("<script>alert(1)</script>")
    response = await client.get(
        "/api/v1/nas/preview", headers=headers, params={"root": "private", "path": "html"}
    )
    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/plain")
    assert "sandbox" in response.headers["content-security-policy"]
    assert response.headers["x-content-type-options"] == "nosniff"
    (home / "binary").write_bytes(b"\x00\x01\x02")
    assert (
        await client.get(
            "/api/v1/nas/preview", headers=headers, params={"root": "private", "path": "binary"}
        )
    ).status_code == 415
    (home / "large").write_bytes(b"x" * 8388609)
    assert (
        await client.get(
            "/api/v1/nas/preview", headers=headers, params={"root": "private", "path": "large"}
        )
    ).status_code == 413


async def test_upload_maintenance_and_expiry_cancel(
    nas_space, monkeypatch: pytest.MonkeyPatch
) -> None:  # type: ignore[no-untyped-def]
    from datetime import timedelta

    from app import maintenance_mode

    client, headers, _root = nas_space
    token = (
        await client.post(
            "/api/v1/nas/uploads", headers=headers, json={"root": "private", "path": "a", "size": 2}
        )
    ).json()["id"]
    monkeypatch.setattr(maintenance_mode.state, "enabled", True)
    assert (
        await client.patch(f"/api/v1/nas/uploads/{token}?offset=0", headers=headers, content=b"ab")
    ).status_code == 423
    monkeypatch.setattr(maintenance_mode.state, "enabled", False)
    from app.core import auth
    from app.core.database import NasUpload

    async with auth.Session() as db:
        row = await db.get(NasUpload, token)
        row.expires_at -= timedelta(days=2)
        await db.commit()
    assert (await client.get(f"/api/v1/nas/uploads/{token}", headers=headers)).status_code == 410
    assert (await client.delete(f"/api/v1/nas/uploads/{token}", headers=headers)).status_code == 200


async def test_duplicates_and_storage_read_only(nas_space) -> None:  # type: ignore[no-untyped-def]
    client, headers, root = nas_space
    await client.get("/api/v1/nas/entries", headers=headers, params={"root": "private"})
    home = root / "user-1"
    (home / "a").write_bytes(b"equal")
    (home / "b").write_bytes(b"equal")
    (home / "c").write_bytes(b"other")
    result = await client.get("/api/v1/nas/duplicates", headers=headers, params={"root": "private"})
    assert result.status_code == 200
    assert sorted(result.json()["groups"][0]["paths"]) == ["a", "b"]
    assert result.json()["algorithm"] == "sha256"
    result = await client.get("/api/v1/nas/storage", headers=headers, params={"root": "private"})
    assert result.status_code == 200
    assert result.json()["total_bytes"] > 0
    assert result.json()["mountpoint"] == "private"
    assert str(root) not in result.text
    assert (home / "a").read_bytes() == b"equal"


async def test_protocol_feasibility_discovery_no_execution(
    nas_space, monkeypatch: pytest.MonkeyPatch
) -> None:  # type: ignore[no-untyped-def]
    import shutil

    client, headers, _root = nas_space
    monkeypatch.setattr(shutil, "which", lambda name: "/not/disclosed" if name == "rsync" else None)
    response = await client.get("/api/v1/nas/protocols", headers=headers)
    assert response.status_code == 200
    assert response.json()["installed"] == {
        "sshd": False,
        "sftp-server": False,
        "smbd": False,
        "rsync": True,
    }
    assert response.json()["sftp_smb_managed"] is False
    assert "/not/disclosed" not in response.text


def test_usb_probe_positive_unknown_and_unavailable(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    base = tmp_path / "sys"
    entry = base / "8:1"
    entry.mkdir(parents=True)
    device = tmp_path / "usb1" / "block"
    device.mkdir(parents=True)
    (entry / "device").symlink_to(device)
    monkeypatch.setattr(nas_fs, "SYS_BLOCK", base)
    assert nas_fs.usb_probe(8, 1) is True
    assert nas_fs.usb_probe(8, 2) is None
    (entry / "device").unlink()
    assert nas_fs.usb_probe(8, 1) is None


async def test_usb_storage_returns_alias_not_host_path(
    nas_space, monkeypatch: pytest.MonkeyPatch
) -> None:  # type: ignore[no-untyped-def]
    client, headers, root = nas_space
    monkeypatch.setattr(nas_fs, "usb_probe", lambda *_: True)
    response = await client.get("/api/v1/nas/storage?root=private", headers=headers)
    assert response.status_code == 200
    data = response.json()
    assert data["usb"] is True and data["mounted"] is True
    assert data["mountpoint"] == "private" and data["mountpoint_is_alias"] is True
    assert data["free_bytes"] >= 0 and data["total_bytes"] > 0
    assert str(root) not in response.text
