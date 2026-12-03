import asyncio

import httpx
import pytest
from pydantic import ValidationError

from app import custom_checks
from app.check_config import Check
from app.core.config import Settings, settings


@pytest.mark.parametrize(
    "host",
    ["example.com", "8.8.8.8", "169.254.169.254", "0.0.0.0", "::", "ff02::1", "100.64.0.1"],  # noqa: S104
)
def test_no_dns_public_metadata_or_unspecified(host: str) -> None:
    with pytest.raises(ValidationError):
        Check(name="bad", kind="tcp", host=host)


def test_closed_configuration() -> None:
    for kwargs in (
        {"path": "/?secret=1"},
        {"path": "//evil.example"},
        {"service": "sshd"},
        {"shell": "id"},
    ):
        with pytest.raises(ValidationError):
            Check(name="test", kind="http", host="127.0.0.1", **kwargs)
    with pytest.raises(ValidationError):
        Settings(health_checks=tuple(Check(name=f"t{i}", kind="tcp", host="::1") for i in range(9)))


async def test_off_and_bounded_concurrency(monkeypatch: pytest.MonkeyPatch) -> None:
    checks = tuple(Check(name=f"t{i}", kind="tcp", host="::1") for i in range(8))
    monkeypatch.setattr(settings, "health_checks", checks)
    monkeypatch.setattr(settings, "health_checks_enabled", False)
    active = maximum = 0

    async def fake(check: Check) -> int:
        nonlocal active, maximum
        active += 1
        maximum = max(maximum, active)
        await asyncio.sleep(0)
        active -= 1
        return 1

    monkeypatch.setattr(custom_checks, "probe", fake)
    assert all(v is None for v in (await custom_checks.HealthChecksProvider().collect()).values())
    assert maximum == 0
    monkeypatch.setattr(settings, "health_checks_enabled", True)
    assert all(v == 1 for v in (await custom_checks.HealthChecksProvider().collect()).values())
    assert maximum == 2


async def test_http_no_redirect_no_proxy_no_body(monkeypatch: pytest.MonkeyPatch) -> None:
    original = httpx.AsyncClient
    seen = []

    def client(**kwargs):  # type: ignore[no-untyped-def]
        assert kwargs["trust_env"] is False
        assert kwargs["follow_redirects"] is False

        def handler(request: httpx.Request) -> httpx.Response:
            seen.append(request)
            return httpx.Response(302, headers={"location": "http://8.8.8.8/private"})

        return original(transport=httpx.MockTransport(handler), **kwargs)

    monkeypatch.setattr(custom_checks.httpx, "AsyncClient", client)
    assert await custom_checks.probe(Check(name="web", kind="http", host="127.0.0.1")) == 0
    assert len(seen) == 1


async def test_command_named_and_timeout(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(settings, "supervised_services", ("sshd",))
    calls = []

    async def runner(*args: str) -> str:
        calls.append(args)
        return "run: sshd: (pid 1) 20s"

    monkeypatch.setattr(custom_checks, "run_command", runner)
    assert await custom_checks.probe(Check(name="ssh", kind="service.status", service="sshd")) == 1
    assert calls == [("sv", "status", "sshd")]
    assert (
        await custom_checks.probe(Check(name="ssh", kind="service.status", service="other")) is None
    )

    async def refused(*args: object):  # type: ignore[no-untyped-def]
        raise ConnectionRefusedError()

    monkeypatch.setattr(asyncio, "open_connection", refused)
    assert await custom_checks.probe(Check(name="tcp", kind="tcp", host="::1")) == 0


def test_duplicate_names_rejected() -> None:
    check = Check(name="web", kind="tcp", host="127.0.0.1")
    with pytest.raises(ValidationError):
        Settings(health_checks=(check, check))


async def test_timeout_unknown_and_writer_closed(monkeypatch: pytest.MonkeyPatch) -> None:
    calls = []

    class Writer:
        def close(self) -> None:
            calls.append("closed")

        async def wait_closed(self) -> None:
            calls.append("waited")

    async def connect(*args: object) -> tuple[None, Writer]:
        return None, Writer()

    monkeypatch.setattr(asyncio, "open_connection", connect)
    check = Check(name="tcp", kind="tcp", host="::1")
    assert await custom_checks.probe(check) == 1
    assert calls == ["closed", "waited"]

    async def timeout(*args: object) -> None:
        raise TimeoutError()

    monkeypatch.setattr(asyncio, "open_connection", timeout)
    assert await custom_checks.probe(check) is None


async def test_catalog_reads_sample_only_and_masks_targets(
    client: httpx.AsyncClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    from collections import deque
    from datetime import UTC, datetime, timedelta

    from app import monitoring
    from app.providers.collector import Snapshot

    monkeypatch.setattr(
        settings, "health_checks", (Check(name="web", kind="tcp", host="192.168.1.2"),)
    )
    monkeypatch.setattr(settings, "health_checks_enabled", True)
    history = deque([Snapshot(timestamp=datetime.now(UTC), metrics={"custom_health": {"web": 1}})])
    monkeypatch.setattr(monitoring.collector, "history", history)
    response = await client.post(
        "/api/v1/auth/login", json={"username": "admin", "password": "a-long-test-password"}
    )
    headers = {"Authorization": "Bearer " + response.json()["access_token"]}
    response = await client.get("/api/v1/health-checks", headers=headers)
    assert response.json()["items"][0]["healthy"] == 1
    assert "192.168" not in response.text
    history[0].timestamp -= timedelta(hours=1)
    response = await client.get("/api/v1/health-checks", headers=headers)
    assert response.json()["stale"] is True
    assert response.json()["items"][0]["healthy"] is None
