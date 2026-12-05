"""Simulation explicite : fixtures synthétiques, pas un test Android réel."""

import asyncio
from pathlib import Path

import pytest

from app.providers.android import BatteryProvider, ServiceProvider, ThermalProvider, run_command
from app.providers.collector import Collector
from app.providers.system import CpuProvider, MemoryProvider, UptimeProvider

FIXTURES = Path(__file__).parent / "fixtures" / "pixel"


async def battery_ok(*args: str) -> str:
    assert args == ("termux-battery-status",)
    return (FIXTURES / "battery.json").read_text()


async def test_pixel_api_available() -> None:
    values = await BatteryProvider(battery_ok).collect()
    assert values["percentage"] == 76
    assert values["temperature"] == 32.4
    assert values["voltage"] is None
    assert values["status"] == "DISCHARGING"


@pytest.mark.parametrize(
    "text", [None, "", "invalid", "[]", "null", '{"percentage":true,"health":12}']
)
async def test_pixel_invalid_battery(text: str | None) -> None:
    async def mock(*args: str) -> str | None:
        return text

    assert all(value is None for value in (await BatteryProvider(mock).collect()).values())


async def test_pixel_denied_sources(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    import app.providers.system as system

    original = system.read_text

    def denied(path: Path) -> str | None:
        if path.name in {"stat", "uptime"}:
            return None
        return original(path)

    monkeypatch.setattr(system, "read_text", denied)
    (tmp_path / "meminfo").write_bytes((FIXTURES / "meminfo").read_bytes())

    async def absent(*args: str) -> None:
        raise FileNotFoundError

    collector = Collector(
        [
            CpuProvider(tmp_path),
            MemoryProvider(tmp_path),
            UptimeProvider(tmp_path),
            BatteryProvider(absent),
            ThermalProvider(tmp_path / "denied"),
        ]
    )
    sample = await collector.sample()
    assert sample.metrics["cpu"] == {"usage_percent": None}
    assert sample.metrics["uptime"]["seconds"] is None  # type: ignore[index]
    assert sample.metrics["thermal"] == {"max_celsius": None}
    assert sample.metrics["memory"]["total_bytes"] == 3880000 * 1024  # type: ignore[index]
    assert sample.metrics["battery"]["percentage"] is None  # type: ignore[index]


async def test_thermal_and_services(tmp_path: Path) -> None:
    for index, value in enumerate(["42000", "35000", "bad", "999999"]):
        zone = tmp_path / f"thermal_zone{index}"
        zone.mkdir()
        (zone / "temp").write_text(value)
    assert (await ThermalProvider(tmp_path).collect())["max_celsius"] == 42

    async def status(*args: str) -> str:
        assert args[:2] == ("sv", "status")
        return "run: api: (pid 12) 10s" if args[2] == "api" else "down: collector: 2s"

    assert await ServiceProvider(("api", "collector"), status).collect() == {
        "api": "up",
        "api.pid": 12,
        "api.uptime_s": 10,
        "collector": "down",
        "collector.pid": None,
        "collector.uptime_s": 2,
    }
    with pytest.raises(ValueError):
        ServiceProvider(("../invalid",))


async def test_subprocess_cleanup() -> None:
    import sys

    assert await run_command(sys.executable, "-c", "print('ok')") == "ok\n"
    assert await run_command(sys.executable, "-c", "raise SystemExit(1)") is None
    task = asyncio.create_task(run_command(sys.executable, "-c", "import time; time.sleep(30)"))
    await asyncio.sleep(0.05)
    task.cancel()
    with pytest.raises(asyncio.CancelledError):
        await task


async def test_telegram_mock() -> None:
    import httpx

    from app.alerts import TemperatureAlert

    requests: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        requests.append(request)
        assert request.url.host == "api.telegram.org"
        return httpx.Response(200, json={"ok": True})

    now = [0.0]
    rule = TemperatureAlert(clock=lambda: now[0])
    async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
        assert await rule.evaluate(None, "", "", client) == "unavailable"
        assert await rule.evaluate(40, "", "", client) == "normal"
        assert await rule.evaluate(65, "", "", client) == "unconfigured"
        assert await rule.evaluate(65, "test-token", "test-chat", client) == "sent"
        assert await rule.evaluate(70, "test-token", "test-chat", client) == "cooldown"
        assert len(requests) == 1
        now[0] = 901
        assert await rule.evaluate(70, "test-token", "test-chat", client) == "sent"


async def test_telegram_failure_no_storm() -> None:
    import httpx

    from app.alerts import TemperatureAlert

    def handler(request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("offline")

    async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
        rule = TemperatureAlert()
        assert await rule.evaluate(70, "test-token", "test-chat", client) == "failed"
        assert await rule.evaluate(70, "test-token", "test-chat", client) == "cooldown"


async def test_temperature_duration_and_missing_resets() -> None:
    import httpx

    from app.alerts import TemperatureAlert

    now = [0.0]
    rule = TemperatureAlert(clock=lambda: now[0], duration_s=30)
    async with httpx.AsyncClient(
        transport=httpx.MockTransport(lambda r: httpx.Response(200, json={"ok": True}))
    ) as client:
        assert await rule.evaluate(70, "test-token", "test-chat", client) == "pending"
        now[0] = 29
        assert await rule.evaluate(70, "test-token", "test-chat", client) == "pending"
        assert await rule.evaluate(None, "test-token", "test-chat", client) == "unavailable"
        now[0] = 30
        assert await rule.evaluate(70, "test-token", "test-chat", client) == "pending"
        now[0] = 60
        assert await rule.evaluate(70, "test-token", "test-chat", client) == "sent"
