from pathlib import Path

import httpx
import pytest

from app.core.config import settings
from app.log_parsers import parse
from app.service_logs import tail


def test_http_private_fields_stripped_and_filter(tmp_path: Path) -> None:
    path = tmp_path / "access.log"
    path.write_text(
        "10.0.0.1 - private-user [30/Nov/2026:12:00:00 +0300] "
        '"POST /login?token=private-token HTTP/1.1" 401 123 '
        '"https://private-origin" "private-agent"\n'
    )
    rows = tail(str(path), "401", "http-common")
    assert rows[0]["message"] == "POST — HTTP 401 — 123 octets"
    assert rows[0]["ts"] == "2026-11-30T09:00:00+00:00"
    assert "private" not in str(rows) and "10.0.0.1" not in str(rows)
    assert tail(str(path), "private-token", "http-common") == []


def test_ssh_and_runit_no_free_text() -> None:
    ssh = parse(
        b"2026-11-30T12:00:00Z private-host sshd[123]: Failed password for "
        b"private-user from private-address port 22 ssh2",
        "sshd",
    )
    assert ssh is not None and ssh["status"] == "denied" and "private" not in str(ssh)
    run = parse(b"run: private-service: (pid 42) 12s", "runit-status")
    assert (
        run is not None
        and run["ts"] == "non fourni"
        and "PID 42" in run["message"]
        and "private" not in str(run)
    )
    assert (
        parse(b"2026-11-30T12:00:00Z down: private-service: 5s, normally up", "runit-status")[
            "status"
        ]
        == "failed"
    )


@pytest.mark.parametrize("format_name", ["http-common", "sshd", "runit-status", "unknown"])
def test_invalid_never_falls_back_to_plaintext(format_name: str) -> None:
    assert parse(b"private-credential: do-not-expose", format_name) is None
    assert parse(b"\xffprivate", format_name) is None


async def test_configured_source_http_route(
    client: httpx.AsyncClient, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    path = tmp_path / "access.log"
    path.write_text(
        "private-host - private-user [30/Nov/2026:12:00:00 +0000] "
        '"GET /private-token HTTP/2" 200 12\n'
    )
    monkeypatch.setattr(settings, "service_log_paths", {"http": str(path)})
    monkeypatch.setattr(settings, "service_log_formats", {"http": "http-common"})
    login = await client.post(
        "/api/v1/auth/login", json={"username": "admin", "password": "a-long-test-password"}
    )
    headers = {"Authorization": "Bearer " + login.json()["access_token"]}
    response = await client.get("/api/v1/service-logs/http", headers=headers)
    assert response.status_code == 200 and response.json()["format"] == "http-common"
    assert (
        response.json()["items"][0]["action"] == "http.request" and "private" not in response.text
    )
