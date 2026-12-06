from pathlib import Path

import httpx
import pytest

from app.service_ports import inventory
from tests.conftest import legacy_user_fixture


def fixture_proc(root: Path) -> None:
    (root / "net").mkdir()
    for table in ("tcp", "tcp6", "udp", "udp6"):
        (root / "net" / table).write_text("header\n")
    (root / "net" / "tcp").write_text(
        "header\n0: 00000000:1F90 00000000:0000 0A 0 0 0 1000 0 42\n"
        "1: 0100007F:0016 00000000:0000 01 0 0 0 1000 0 99\n"
    )
    (root / "net" / "udp6").write_text(
        "header\n0: 00000000000000000000000000000000:0035 0:0000 07 0 0 0 1000 0 43\n"
    )
    (root / "123" / "fd").mkdir(parents=True)
    (root / "123" / "stat").write_text("123 (private process) " + " ".join(["1"] * 25))
    (root / "123" / "fd" / "3").symlink_to("socket:[42]")


def test_passive_inventory_maps_inode_not_port(tmp_path: Path) -> None:
    fixture_proc(tmp_path)
    data = inventory(tmp_path, {"web": 123})
    assert data["status"] == "ok"
    assert data["items"] == [
        {
            "protocol": "tcp",
            "family": "ipv4",
            "port": 8080,
            "binding": "wildcard",
            "services": ["web"],
        },
        {"protocol": "udp", "family": "ipv6", "port": 53, "binding": "wildcard", "services": []},
    ]
    assert "private" not in str(data)
    assert "42" not in str(data)


def test_unreadable_partial_malformed_and_bounds(tmp_path: Path) -> None:
    assert inventory(tmp_path, {})["status"] == "unavailable"
    fixture_proc(tmp_path)
    (tmp_path / "net" / "tcp6").write_bytes(b"x" * 262145)
    with (tmp_path / "net" / "tcp").open("a") as handle:
        handle.write("bad\n0: nonsense 0 0A 0 0 0 0 0 12\n")
    data = inventory(tmp_path, {"web": 555})
    assert data["status"] == "partial"
    assert data["unresolved_services"] == ["web"]
    assert len(data["items"]) == 2


async def test_ports_api_auth_staleness_cache(
    client: httpx.AsyncClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    from app import service_ports

    assert (await client.get("/api/v1/services/ports")).status_code == 401
    response = await client.post(
        "/api/v1/auth/login", json={"username": "admin", "password": "a-long-test-password"}
    )
    headers = {"Authorization": "Bearer " + response.json()["access_token"]}
    calls = []

    def fake(root: Path, pids: dict[str, int]) -> dict[str, object]:
        calls.append(pids)
        return {"status": "unavailable", "items": [], "unresolved_services": []}

    monkeypatch.setattr(service_ports, "inventory", fake)
    monkeypatch.setattr(service_ports, "cache", None)
    for _ in range(2):
        response = await client.get("/api/v1/services/ports", headers=headers)
        assert response.status_code == 200
        assert response.json()["service_sample_stale"] is True
    assert calls == [{}]


def test_fd_limit_and_process_disappearance(tmp_path: Path) -> None:
    fixture_proc(tmp_path)
    for number in range(4, 261):
        (tmp_path / "123" / "fd" / str(number)).symlink_to("socket:[43]")
    data = inventory(tmp_path, {"web": 123})
    assert data["status"] == "partial"
    assert data["unresolved_services"] == ["web"]
    assert all(not item["services"] for item in data["items"])
    (tmp_path / "123" / "stat").unlink()
    assert inventory(tmp_path, {"web": 123})["unresolved_services"] == ["web"]


async def test_ports_reader_denied_operator_allowed(client: httpx.AsyncClient) -> None:
    response = await client.post(
        "/api/v1/auth/login", json={"username": "admin", "password": "a-long-test-password"}
    )
    admin = {"Authorization": "Bearer " + response.json()["access_token"]}
    for role, expected in (("reader", 403), ("operator", 200)):
        response = await legacy_user_fixture(
            headers=admin,
            json={"username": role, "password": "test-ports-password", "role": role},
        )
        assert response.status_code == 201
        response = await client.post(
            "/api/v1/auth/login", json={"username": role, "password": "test-ports-password"}
        )
        headers = {"Authorization": "Bearer " + response.json()["access_token"]}
        assert (await client.get("/api/v1/services/ports", headers=headers)).status_code == expected
