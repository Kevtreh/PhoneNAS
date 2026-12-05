import os
import time
from pathlib import Path

import httpx
import pytest

from app import cleanup as module
from app.cleanup import Cleanup, PreviewRequest, directory_fd, scan
from app.core.config import settings


def old_file(path: Path) -> None:
    path.write_text("cache data")
    old = time.time() - 86400 * 3
    os.utime(path, (old, old))


async def headers(client: httpx.AsyncClient) -> dict[str, str]:
    response = await client.post(
        "/api/v1/auth/login", json={"username": "admin", "password": "a-long-test-password"}
    )
    return {"Authorization": "Bearer " + response.json()["access_token"]}


async def test_cleanup_preview_execute_and_replay(
    client: httpx.AsyncClient, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    root = tmp_path / "dedicated-cache"
    root.mkdir()
    old_file(root / "old.tmp")
    (root / "fresh.tmp").write_text("fresh")
    old_file(root / "keep.db")
    (root / "nested").mkdir()
    outside = tmp_path / "outside.tmp"
    old_file(outside)
    (root / "link.tmp").symlink_to(outside)
    os.link(outside, root / "hardlink.tmp")
    monkeypatch.setattr(settings, "cleanup_roots", {"cache": str(root)})
    monkeypatch.setattr(module, "cleanup", Cleanup())
    auth = await headers(client)
    preview = await client.post(
        "/api/v1/maintenance/cleanup/preview", headers=auth, json={"root": "cache"}
    )
    assert preview.status_code == 200
    assert preview.json()["files"] == [{"name": "old.tmp", "bytes": 10}]
    assert (root / "old.tmp").exists()  # preview n'a rien modifié
    body = {"token": preview.json()["token"], "confirm": True}
    assert (
        await client.post("/api/v1/maintenance/cleanup/execute", headers=auth, json=body)
    ).status_code == 403
    monkeypatch.setattr(settings, "cleanup_enabled", True)
    result = await client.post("/api/v1/maintenance/cleanup/execute", headers=auth, json=body)
    assert result.json() == {"status": "ok", "deleted": 1, "bytes": 10}
    assert not (root / "old.tmp").exists()
    assert outside.exists() and (root / "keep.db").exists() and (root / "fresh.tmp").exists()
    assert (
        await client.post("/api/v1/maintenance/cleanup/execute", headers=auth, json=body)
    ).status_code == 409


@pytest.mark.parametrize("change", ["file", "preserve-mtime", "symlink", "root"])
async def test_cleanup_detects_changed_preview(
    client: httpx.AsyncClient, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, change: str
) -> None:
    root = tmp_path / "cache"
    root.mkdir()
    old_file(root / "old.tmp")
    monkeypatch.setattr(settings, "cleanup_roots", {"cache": str(root)})
    monkeypatch.setattr(settings, "cleanup_enabled", True)
    monkeypatch.setattr(module, "cleanup", Cleanup())
    auth = await headers(client)
    preview = await client.post(
        "/api/v1/maintenance/cleanup/preview", headers=auth, json={"root": "cache"}
    )
    if change == "file":
        (root / "old.tmp").write_text("changed!")
    elif change == "preserve-mtime":
        info = (root / "old.tmp").stat()
        (root / "old.tmp").write_text("new-cache!")
        os.utime(root / "old.tmp", ns=(info.st_atime_ns, info.st_mtime_ns))
    elif change == "symlink":
        (root / "old.tmp").unlink()
        (root / "old.tmp").symlink_to(tmp_path / "target")
    else:
        root.rename(tmp_path / "previous")
        root.mkdir()
    result = await client.post(
        "/api/v1/maintenance/cleanup/execute",
        headers=auth,
        json={"token": preview.json()["token"], "confirm": True},
    )
    assert result.json()["status"] == "failed"
    assert result.json()["deleted"] == 0


async def test_preview_expiry_owner_capacity(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from fastapi import HTTPException

    from app.core.database import User

    root = tmp_path / "cache"
    root.mkdir()
    old_file(root / "old.log")
    monkeypatch.setattr(settings, "cleanup_roots", {"cache": str(root)})
    monkeypatch.setattr(settings, "cleanup_enabled", True)
    service = Cleanup()
    plan = await service.preview(1, PreviewRequest(root="cache"))
    body = module.ExecuteRequest(token=str(plan["token"]), confirm=True)
    with pytest.raises(HTTPException) as owner:
        await service.execute(User(id=2), body, None)
    assert owner.value.status_code == 409
    for _ in range(31):
        await service.preview(1, PreviewRequest(root="cache"))
    with pytest.raises(HTTPException) as capacity:
        await service.preview(1, PreviewRequest(root="cache"))
    assert capacity.value.status_code == 429
    original = time.monotonic()
    monkeypatch.setattr(module.time, "monotonic", lambda: original + 121)
    with pytest.raises(HTTPException) as expired:
        await service.execute(User(id=1), body, None)
    assert expired.value.status_code == 409


def test_root_guards(tmp_path: Path) -> None:
    with pytest.raises(ValueError):
        directory_fd("/")
    with pytest.raises(ValueError):
        directory_fd("relative")
    actual = tmp_path / "actual"
    actual.mkdir()
    link = tmp_path / "link"
    link.symlink_to(actual, target_is_directory=True)
    with pytest.raises(OSError):
        directory_fd(str(link / "nested"))
    actual.chmod(0o777)
    with pytest.raises(ValueError):
        scan(str(actual), 24, time.time())


async def test_no_validation_echo(client: httpx.AsyncClient) -> None:
    secret = "private-password-" * 30
    result = await client.post("/api/v1/auth/login", json={"username": "admin", "password": secret})
    assert result.status_code == 422
    assert secret not in result.text


async def test_cleanup_pre_audit_failure_does_not_delete(
    client: httpx.AsyncClient, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    root = tmp_path / "cache"
    root.mkdir()
    old_file(root / "old.tmp")
    monkeypatch.setattr(settings, "cleanup_roots", {"cache": str(root)})
    monkeypatch.setattr(settings, "cleanup_enabled", True)
    service = Cleanup()
    result = await service.preview(1, PreviewRequest(root="cache"))
    from app.core.database import User

    def unavailable():  # type: ignore[no-untyped-def]
        raise RuntimeError("audit offline")

    monkeypatch.setattr(module, "Session", unavailable)
    with pytest.raises(RuntimeError):
        await service.execute(
            User(id=1), module.ExecuteRequest(token=str(result["token"]), confirm=True), None
        )
    assert (root / "old.tmp").exists()


async def test_orm_errors_do_not_echo_parameters(
    client: httpx.AsyncClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    from sqlalchemy.exc import OperationalError

    from app.core import auth

    def unavailable():  # type: ignore[no-untyped-def]
        raise OperationalError(
            "private-query", {"credential": "private-sensitive-value"}, Exception("offline")
        )

    monkeypatch.setattr(auth, "Session", unavailable)
    result = await client.post(
        "/api/v1/auth/login", json={"username": "admin", "password": "a-long-test-password"}
    )
    assert result.status_code == 503
    assert "private" not in result.text and "credential" not in result.text
    assert auth.pending_logins == {}


@pytest.mark.parametrize(
    "kind,name,selected",
    [
        ("cache", "entry.bin", True),
        ("temporary", "entry", True),
        ("logs", "service.log.2.gz", True),
        ("logs", "entry.bin", False),
        ("selective", "entry.bin", False),
    ],
)
async def test_recursive_policy_preview_execute(
    client: httpx.AsyncClient,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    kind: str,
    name: str,
    selected: bool,
) -> None:
    root = tmp_path / "cache"
    nested = root / "first" / "second"
    nested.mkdir(parents=True)
    old_file(nested / name)
    (nested / "fresh.tmp").write_text("fresh")
    outside = tmp_path / "outside"
    outside.mkdir()
    old_file(outside / "outside.tmp")
    (root / "external").symlink_to(outside, target_is_directory=True)
    monkeypatch.setattr(settings, "cleanup_roots", {"cache": str(root)})
    monkeypatch.setattr(settings, "cleanup_root_types", {"cache": kind})
    monkeypatch.setattr(settings, "cleanup_enabled", True)
    monkeypatch.setattr(module, "cleanup", Cleanup())
    auth = await headers(client)
    flat = await client.post(
        "/api/v1/maintenance/cleanup/preview", headers=auth, json={"root": "cache"}
    )
    assert flat.json()["files"] == []
    preview = await client.post(
        "/api/v1/maintenance/cleanup/preview",
        headers=auth,
        json={"root": "cache", "recursive": True},
    )
    assert preview.status_code == 200
    assert preview.json()["files"] == (
        [{"name": "first/second/" + name, "bytes": 10}] if selected else []
    )
    assert (nested / name).exists()
    response = await client.post(
        "/api/v1/maintenance/cleanup/execute",
        headers=auth,
        json={"token": preview.json()["token"], "confirm": True},
    )
    assert response.json()["status"] == "ok" and response.json()["deleted"] == int(selected)
    assert (nested / name).exists() is not selected
    assert (outside / "outside.tmp").exists() and (nested / "fresh.tmp").exists()
    assert nested.is_dir()  # jamais de rmdir implicite


@pytest.mark.parametrize("change", ["parent", "parent-symlink", "type", "permissions"])
async def test_recursive_preview_parent_and_policy_changes(
    client: httpx.AsyncClient, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, change: str
) -> None:
    root = tmp_path / "cache"
    nested = root / "nested"
    nested.mkdir(parents=True)
    old_file(root / "first.tmp")
    old_file(nested / "old.tmp")
    monkeypatch.setattr(settings, "cleanup_roots", {"cache": str(root)})
    monkeypatch.setattr(settings, "cleanup_enabled", True)
    monkeypatch.setattr(module, "cleanup", Cleanup())
    auth = await headers(client)
    preview = await client.post(
        "/api/v1/maintenance/cleanup/preview",
        headers=auth,
        json={"root": "cache", "recursive": True},
    )
    assert preview.status_code == 200
    if change == "parent":
        nested.rename(root / "saved")
        nested.mkdir()
        (root / "saved" / "old.tmp").rename(nested / "old.tmp")
    elif change == "parent-symlink":
        nested.rename(root / "saved")
        nested.symlink_to(root / "saved", target_is_directory=True)
    elif change == "type":
        monkeypatch.setattr(settings, "cleanup_root_types", {"cache": "cache"})
    else:
        nested.chmod(0o777)
    response = await client.post(
        "/api/v1/maintenance/cleanup/execute",
        headers=auth,
        json={"token": preview.json()["token"], "confirm": True},
    )
    assert (
        response.status_code == 409 if change == "type" else response.json()["status"] == "failed"
    )
    assert (root / "first.tmp").exists() and (nested / "old.tmp").exists()


def test_recursive_depth_and_hardlinks(tmp_path: Path) -> None:
    root = tmp_path / "cache"
    root.mkdir()
    old_file(root / "old.tmp")
    os.link(root / "old.tmp", root / "hard.tmp")
    assert module.scan_tree(str(root), 24, time.time(), True, "cache")[2] == ()
    nested = root
    for _ in range(9):
        nested /= "nested"
        nested.mkdir()
    with pytest.raises(ValueError):
        module.scan_tree(str(root), 24, time.time(), True, "cache")


def test_recursive_size_and_entry_budgets(tmp_path: Path) -> None:
    root = tmp_path / "cache"
    root.mkdir()
    target = root / "large.tmp"
    with target.open("wb") as stream:
        stream.truncate(129 * 1024 * 1024)  # fichier sparse temporaire, aucune donnée réelle
    old = time.time() - 3 * 86400
    os.utime(target, (old, old))
    with pytest.raises(ValueError):
        module.scan_tree(str(root), 24, time.time(), True, "cache")
    target.unlink()
    for index in range(1001):
        (root / str(index)).touch()
        os.utime(root / str(index), (old, old))
    with pytest.raises(ValueError):
        module.scan_tree(str(root), 24, time.time(), True, "cache")
