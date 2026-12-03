from datetime import UTC, datetime

import httpx
import pytest

from app import monitoring, power
from app.core.database import PowerProfile
from app.providers.collector import Snapshot


async def test_profiles_persist_apply_and_guard(
    client: httpx.AsyncClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(power, "policy", power.Policy())
    async with power.Session() as db:
        db.add_all(
            [
                PowerProfile(
                    name=name,
                    interval_s=seconds,
                    pause_heavy=paused,
                    thermal_limit_c=60,
                    is_active=name == "balanced",
                )
                for name, seconds, paused in (
                    ("performance", 5, False),
                    ("balanced", 10, False),
                    ("eco", 30, True),
                )
            ]
        )
        await db.commit()
    response = await client.post(
        "/api/v1/auth/login", json={"username": "admin", "password": "a-long-test-password"}
    )
    headers = {"Authorization": "Bearer " + response.json()["access_token"]}
    assert (await client.get("/api/v1/maintenance/power")).status_code == 401
    assert len((await client.get("/api/v1/maintenance/power", headers=headers)).json()) == 3
    assert (await client.post("/api/v1/maintenance/power/eco/activate", headers=headers)).json()[
        "is_active"
    ] is True
    assert power.policy.interval_s == 30 and not power.heavy_allowed()
    assert (
        await client.put(
            "/api/v1/maintenance/power/eco",
            headers=headers,
            json={"interval_s": 20, "pause_heavy": False, "thermal_limit_c": 65},
        )
    ).status_code == 200
    assert power.policy.interval_s == 20
    await power.load_policy()
    assert power.policy.name == "eco"
    rows = (await client.get("/api/v1/maintenance/power", headers=headers)).json()
    assert sum(row["is_active"] for row in rows) == 1
    assert (
        await client.put(
            "/api/v1/maintenance/power/eco",
            headers=headers,
            json={"interval_s": 0, "pause_heavy": False, "thermal_limit_c": 65},
        )
    ).status_code == 422
    monitoring.collector.history.append(
        Snapshot(timestamp=datetime.now(UTC), metrics={"thermal": {"max_celsius": 70}})
    )
    try:
        assert not power.heavy_allowed()
    finally:
        monitoring.collector.history.clear()
