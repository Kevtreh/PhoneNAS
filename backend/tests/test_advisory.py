from datetime import UTC, datetime, timedelta
from pathlib import Path

import httpx
import pytest
from pydantic import ValidationError

from app.advisory import battery_advice, forecast
from app.core.config import Settings
from app.process_advice import rank, scan
from tests.conftest import legacy_user_fixture


def test_linear_forecast_and_refusals() -> None:
    now = datetime.now(UTC).replace(minute=0, second=0, microsecond=0)
    points = [(now - timedelta(hours=48 - i), 1000 - i * 10.0) for i in range(49)]
    result = forecast(points, now)
    assert result == {"days_until_full": 2.17, "r_squared": 1.0, "reason": "linear_estimate"}
    assert forecast(points[:10], now)["reason"] == "insufficient_data"
    assert forecast(points, now + timedelta(hours=3))["reason"] == "insufficient_data"
    assert forecast([(ts, 1.0) for ts, _ in points], now)["reason"] == "not_filling"
    assert forecast([(ts, 2000 - v) for ts, v in points], now)["reason"] == "not_filling"
    assert forecast(points[:20] + points[25:], now)["reason"] == "gaps"
    assert forecast([(ts, 1e12 - v) for ts, v in points], now)["days_until_full"] is None
    assert forecast([(ts, float("nan")) for ts, _ in points], now)["days_until_full"] is None
    noisy = [(ts, (1000 if i % 2 else 500) - i) for i, (ts, _) in enumerate(points)]
    assert forecast(noisy, now)["reason"] == "unreliable"


def test_battery_72_complete_hours_not_means_or_gaps() -> None:
    now = datetime.now(UTC).replace(minute=0, second=0, microsecond=0)
    rows = [(now - timedelta(hours=i), 100.0, 60) for i in range(1, 73)]
    assert battery_advice(rows, now)
    assert not battery_advice(rows[:-1], now)
    assert not battery_advice([(ts, 100.0, 59) for ts, _, _ in rows], now)
    assert not battery_advice([*rows[:-1], (rows[-1][0], 99.0, 60)], now)


def test_process_counters_identity_memory_and_read_limits(tmp_path: Path) -> None:
    fields = ["0"] * 23
    fields[11], fields[12], fields[19], fields[21] = "10", "20", "123", "100"
    (tmp_path / "42").mkdir()
    (tmp_path / "42" / "stat").write_text("42 (secret password) " + " ".join(fields))
    data, complete = scan(tmp_path)
    assert complete and data[42][0:2] == (123, 30)
    assert "secret" not in str(data)
    rows = rank(data, {42: (123, 40, 104857600), 43: (1, 1, 1)}, 1, 100)
    assert rows[0]["pid"] == 42 and rows[0]["cpu_percent_one_core"] == 10
    assert "Aucun arrêt automatique" in rows[0]["suggestion"]
    assert rows[1]["cpu_percent_one_core"] is None
    assert rank(data, {42: (124, 40, 1)}, 1, 100)[0]["cpu_percent_one_core"] is None
    (tmp_path / "42" / "stat").write_text("x" * 4097)
    assert scan(tmp_path) == ({}, False)
    assert scan(tmp_path / "missing") == ({}, False)
    assert len(rank({}, {i: (1, 1, 1) for i in range(50)}, 1, 100)) == 20


@pytest.mark.parametrize(
    "names", [("bad/name",), ("sshd", "sshd"), tuple(f"s{i}" for i in range(9))]
)
def test_service_declaration_validated(names: tuple[str, ...]) -> None:
    with pytest.raises(ValidationError):
        Settings(supervised_services=names)


def test_service_declaration_without_code() -> None:
    from app.providers.android import ServiceProvider

    config = Settings(supervised_services=("new-worker",), managed_services=())
    assert ServiceProvider(config.supervised_services).names == ("new-worker",)
    assert not config.service_actions_enabled
    assert config.managed_services == ()


async def test_advisory_and_check_catalog_auth(client: httpx.AsyncClient) -> None:
    assert (await client.get("/api/v1/system/advisory")).status_code == 401
    response = await client.post(
        "/api/v1/auth/login", json={"username": "admin", "password": "a-long-test-password"}
    )
    headers = {"Authorization": "Bearer " + response.json()["access_token"]}
    response = await client.get("/api/v1/system/advisory", headers=headers)
    assert response.status_code == 200
    assert response.json()["storage"][0]["forecast"]["days_until_full"] is None
    assert response.json()["battery_history_sufficient"] is False
    response = await client.get("/api/v1/health-checks", headers=headers)
    assert response.status_code == 200
    assert response.json()["items"] == []


async def test_process_route_reader_denied_and_operator_cache(
    client: httpx.AsyncClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    from app import process_advice

    calls = []

    async def fake() -> dict[str, object]:
        calls.append(True)
        return {"status": "unavailable", "items": [], "sample_window_s": 0.1}

    monkeypatch.setattr(process_advice, "collect", fake)
    monkeypatch.setattr(process_advice, "cache", None)
    assert (await client.get("/api/v1/system/process-advice")).status_code == 401
    response = await client.post(
        "/api/v1/auth/login", json={"username": "admin", "password": "a-long-test-password"}
    )
    admin = {"Authorization": "Bearer " + response.json()["access_token"]}
    for role, expected in (("reader", 403), ("operator", 200)):
        await legacy_user_fixture(
            headers=admin,
            json={"username": role, "password": "test-process-password", "role": role},
        )
        response = await client.post(
            "/api/v1/auth/login", json={"username": role, "password": "test-process-password"}
        )
        headers = {"Authorization": "Bearer " + response.json()["access_token"]}
        for _ in range(2):
            assert (
                await client.get("/api/v1/system/process-advice", headers=headers)
            ).status_code == expected
    assert len(calls) == 1


async def test_new_service_visible_read_only(
    client: httpx.AsyncClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    from app.core.config import settings

    monkeypatch.setattr(settings, "supervised_services", ("new-worker",))
    monkeypatch.setattr(settings, "service_actions_enabled", False)
    response = await client.post(
        "/api/v1/auth/login", json={"username": "admin", "password": "a-long-test-password"}
    )
    headers = {"Authorization": "Bearer " + response.json()["access_token"]}
    response = await client.get("/api/v1/services", headers=headers)
    assert response.json()["items"][0]["name"] == "new-worker"
    assert response.json()["items"][0]["manageable"] is False


async def test_advisory_integrates_hourly_db_and_fresh_snapshot(
    client: httpx.AsyncClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    from collections import deque

    from app import advisory, monitoring
    from app.core import auth
    from app.core.database import MetricHour
    from app.providers.collector import Snapshot

    now = datetime.now(UTC)
    hour = now.replace(minute=0, second=0, microsecond=0)
    async with auth.Session() as db:
        for i in range(1, 73):
            db.add(
                MetricHour(
                    ts=hour - timedelta(hours=i),
                    metric_key="battery.percentage",
                    avg=100,
                    minimum=100,
                    maximum=100,
                    count=60,
                )
            )
        for i in range(49):
            value = 1000 - 10 * i
            db.add(
                MetricHour(
                    ts=hour - timedelta(hours=48 - i),
                    metric_key="storage.free_bytes",
                    avg=value,
                    minimum=value,
                    maximum=value,
                    count=60,
                )
            )
        await db.commit()
    monkeypatch.setattr(
        monitoring.collector,
        "history",
        deque(
            [
                Snapshot(
                    timestamp=now,
                    metrics={
                        "battery": {"percentage": 100},
                        "thermal": {"max_celsius": 65},
                        "storage": {"used_percent": 95},
                    },
                )
            ]
        ),
    )
    response = await client.post(
        "/api/v1/auth/login", json={"username": "admin", "password": "a-long-test-password"}
    )
    headers = {"Authorization": "Bearer " + response.json()["access_token"]}
    result = (await client.get("/api/v1/system/advisory", headers=headers)).json()
    assert result["battery_history_sufficient"] is True
    assert 2.0 < result["storage"][0]["forecast"]["days_until_full"] <= 2.17
    assert len(result["recommendations"]) == 3
    monkeypatch.setattr(monitoring.collector, "history", deque())
    result = await advisory.advice(None)  # type: ignore[arg-type]
    assert result["sample_stale"] is True
    assert result["recommendations"] == []
