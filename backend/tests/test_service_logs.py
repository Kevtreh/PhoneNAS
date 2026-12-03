import json
from pathlib import Path

import httpx
import pytest

from app.core.config import settings
from app.service_logs import tail


def line(**extra: object) -> str:
    return (
        json.dumps(
            {
                "ts": "2026-11-30T12:00:00+00:00",
                "level": "INFO",
                "action": "login",
                "status": "ok",
                **extra,
            }
        )
        + "\n"
    )


def test_logs_only_allowlisted_fields(tmp_path: Path) -> None:
    path = tmp_path / "app.jsonl"
    path.write_text(
        line(message="private credential", password="do-not-echo")
        + "raw secret: invisible\n"
        + line(action="arbitrary-secret")
        + line(ts="bad")
        + line(status="unknown")
        + "[]\n"
    )
    result = tail(str(path), "")
    assert result == [
        {"ts": "2026-11-30T12:00:00+00:00", "level": "INFO", "action": "login", "status": "ok"}
    ]
    assert tail(str(path), "denied") == []
    path.unlink()
    source = tmp_path / "elsewhere"
    source.write_text(line())
    path.symlink_to(source)
    with pytest.raises(OSError):
        tail(str(path), "")


def test_logs_bounded(tmp_path: Path) -> None:
    path = tmp_path / "app.jsonl"
    path.write_text(line() * 1000)
    assert len(tail(str(path), "")) == 200


async def test_log_routes(
    client: httpx.AsyncClient, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    path = tmp_path / "app.jsonl"
    path.write_text(line(message="secret value"))
    monkeypatch.setattr(settings, "service_log_paths", {"application": str(path)})
    assert (await client.get("/api/v1/service-logs/application")).status_code == 401
    login = await client.post(
        "/api/v1/auth/login", json={"username": "admin", "password": "a-long-test-password"}
    )
    headers = {"Authorization": "Bearer " + login.json()["access_token"]}
    assert (await client.get("/api/v1/service-logs", headers=headers)).json() == {
        "items": ["application"]
    }
    result = await client.get("/api/v1/service-logs/application", headers=headers)
    assert result.status_code == 200
    assert "secret" not in result.text and str(tmp_path) not in result.text
    assert (await client.get("/api/v1/service-logs/unknown", headers=headers)).status_code == 404


async def test_logs_sse_bounded_and_missing(
    client: httpx.AsyncClient, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from app import service_logs

    path = tmp_path / "app.jsonl"
    path.write_text(line(message="never-send-this"))
    monkeypatch.setattr(settings, "service_log_paths", {"app": str(path)})
    login = await client.post(
        "/api/v1/auth/login", json={"username": "admin", "password": "a-long-test-password"}
    )
    headers = {"Authorization": "Bearer " + login.json()["access_token"]}

    async def instant(seconds: float) -> None:
        pass

    monkeypatch.setattr(service_logs.asyncio, "sleep", instant)
    result = await client.get("/api/v1/service-logs/app/stream", headers=headers)
    assert result.text.count("data: ") == 6
    assert "never-send-this" not in result.text
    path.unlink()
    missing = await client.get("/api/v1/service-logs/app", headers=headers)
    assert missing.status_code == 409 and str(tmp_path) not in missing.text
    stream = await client.get("/api/v1/service-logs/app/stream", headers=headers)
    assert '"status": "unavailable"' in stream.text
