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


async def seed_resources(client: httpx.AsyncClient) -> dict[str, str]:
    async with power.Session() as db:
        db.add(
            PowerProfile(
                name="balanced",
                interval_s=10,
                pause_heavy=False,
                thermal_limit_c=60,
                is_active=True,
            )
        )
        await db.commit()
    login = await client.post(
        "/api/v1/auth/login", json={"username": "admin", "password": "a-long-test-password"}
    )
    return {"Authorization": "Bearer " + login.json()["access_token"]}


async def test_profile_workers_services_separate_confirmation(
    client: httpx.AsyncClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    from sqlalchemy import select

    from app.core.config import settings
    from app.core.database import Audit
    from app.service_actions import ServiceActions

    monkeypatch.setattr(power, "policy", power.Policy())
    monkeypatch.setattr(settings, "managed_services", ("sync",))
    states = {"sync": "up"}
    mutations = []

    async def runner(*args: str) -> str:
        if args[:2] == ("sv", "status"):
            return "run: sync: (pid 1) 2s" if states["sync"] == "up" else "down: sync: 2s"
        mutations.append(args)
        states["sync"] = "up" if args[3] == "up" else "down"
        return "ok"

    engine = ServiceActions(runner=runner)
    monkeypatch.setattr(power, "actions", engine)
    headers = await seed_resources(client)
    body = {
        "interval_s": 30,
        "workers": 1,
        "pause_heavy": False,
        "thermal_limit_c": 60,
        "service_states": {"sync": "down"},
    }
    edited = await client.put("/api/v1/maintenance/power/balanced", headers=headers, json=body)
    assert edited.status_code == 200 and power.policy.workers == 1
    version = edited.json()["version"]
    assert states["sync"] == "up" and mutations == []
    assert (
        await client.post("/api/v1/maintenance/power/balanced/activate", headers=headers)
    ).status_code == 200
    assert states["sync"] == "up"
    preview = (
        await client.get("/api/v1/maintenance/power/balanced/services", headers=headers)
    ).json()
    assert preview["items"] == [{"name": "sync", "current": "up", "desired": "down"}]
    path = "/api/v1/maintenance/power/balanced/services/sync"
    apply = {"version": preview["version"], "expected_state": "up", "confirm": True}
    assert (await client.post(path, headers=headers, json=apply)).status_code == 403
    monkeypatch.setattr(settings, "service_actions_enabled", True)
    assert (
        await client.post(path, headers=headers, json={**apply, "confirm": False})
    ).status_code == 422
    assert (
        await client.post(path, headers=headers, json={**apply, "version": version})
    ).status_code == 409
    result = await client.post(path, headers=headers, json=apply)
    assert result.status_code == 200 and states["sync"] == "down"
    assert mutations == [("sv", "-w", "1", "down", "sync")]
    assert (await client.post(path, headers=headers, json=apply)).status_code == 409
    async with power.Session() as db:
        assert (
            await db.scalar(
                select(Audit).where(Audit.action == "services.stop", Audit.status == "requested")
            )
            is not None
        )
    # Rollback explicite : une seule mutation initiale, retour par moteur d'actions existant.
    await engine.execute("sync", "start", 1, None, expected_state="down")
    assert states["sync"] == "up"


async def test_resources_validation_and_whitelist_revocation(
    client: httpx.AsyncClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    from app.core.config import settings
    from app.core.database import User

    headers = await seed_resources(client)
    body = {
        "interval_s": 10,
        "workers": 2,
        "pause_heavy": False,
        "thermal_limit_c": 60,
        "service_states": {"sync": "down"},
    }
    path = "/api/v1/maintenance/power/balanced"
    assert (await client.put(path, headers=headers, json=body)).status_code == 422
    monkeypatch.setattr(settings, "managed_services", ("sync",))
    assert (await client.put(path, headers=headers, json={**body, "workers": 9})).status_code == 422
    assert (
        await client.put(path, headers=headers, json={**body, "service_states": {"../sh": "up"}})
    ).status_code == 422
    assert (await client.put(path, headers=headers, json=body)).status_code == 200
    monkeypatch.setattr(settings, "managed_services", ())
    # Une réduction de liste blanche ne rend pas la lecture des profils inutilisable.
    assert (await client.get("/api/v1/maintenance/power", headers=headers)).status_code == 200
    assert (await client.get(path + "/services", headers=headers)).status_code == 409
    async with power.Session() as db:
        actor = await db.get(User, 1)
        assert actor is not None
        actor.role = "reader"
        await db.commit()
    assert (await client.get(path + "/services", headers=headers)).status_code == 403
    assert (
        await client.get("/api/v1/maintenance/power/catalog", headers=headers)
    ).status_code == 403


async def test_profile_expected_state_rechecked_inside_action_lock(
    client: httpx.AsyncClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    from app.core.config import settings
    from app.service_actions import ServiceActions

    headers = await seed_resources(client)
    monkeypatch.setattr(settings, "managed_services", ("sync",))
    monkeypatch.setattr(settings, "service_actions_enabled", True)
    count = 0
    mutations = []

    async def runner(*args: str) -> str:
        nonlocal count
        if args[:2] == ("sv", "status"):
            count += 1
            return "run: sync: (pid 1) 2s" if count == 1 else "down: sync: 2s"
        mutations.append(args)
        return "ok"

    monkeypatch.setattr(power, "actions", ServiceActions(runner=runner))
    body = {
        "interval_s": 10,
        "pause_heavy": False,
        "thermal_limit_c": 60,
        "service_states": {"sync": "down"},
    }
    profile = (
        await client.put("/api/v1/maintenance/power/balanced", headers=headers, json=body)
    ).json()
    response = await client.post(
        "/api/v1/maintenance/power/balanced/services/sync",
        headers=headers,
        json={"confirm": True, "expected_state": "up", "version": profile["version"]},
    )
    assert response.status_code == 409 and mutations == []


async def test_collector_worker_concurrency_is_bounded() -> None:
    import asyncio

    from app.providers.collector import Collector

    count = 0
    peak = 0
    workers = 2

    class Provider:
        timeout_s = 1.0

        def __init__(self, name: str) -> None:
            self.name = name

        def available(self) -> bool:
            return True

        async def collect(self) -> dict[str, float]:
            nonlocal count, peak
            count += 1
            peak = max(peak, count)
            try:
                await asyncio.sleep(0.001)
                return {"value": 1.0}
            finally:
                count -= 1

    collector = Collector([Provider(str(i)) for i in range(7)], workers=lambda: workers)
    assert len((await collector.sample()).metrics) == 7
    assert peak == 2 and count == 0
    workers = 1
    peak = 0
    await collector.sample()
    assert peak == 1 and count == 0
    workers = 0
    with pytest.raises(ValueError):
        await collector.sample()
