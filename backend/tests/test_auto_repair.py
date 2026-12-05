from datetime import UTC, datetime, timedelta

import httpx
import pytest
from sqlalchemy import select

from app import auto_repair
from app.core.config import settings
from app.core.database import Audit, RepairPolicy, User
from app.providers.collector import Snapshot
from app.service_actions import ServiceActions


async def setup(
    client: httpx.AsyncClient, monkeypatch: pytest.MonkeyPatch
) -> tuple[dict[str, str], datetime]:
    monkeypatch.setattr(settings, "managed_services", ("sync",))
    monkeypatch.setattr(settings, "supervised_services", ("sync",))
    login = await client.post(
        "/api/v1/auth/login", json={"username": "admin", "password": "a-long-test-password"}
    )
    headers = {"Authorization": "Bearer " + login.json()["access_token"]}
    saved = await client.put(
        "/api/v1/auto-repair/sync", headers=headers, json={"enabled": True, "down_duration_s": 10}
    )
    assert saved.status_code == 200
    base = datetime.now(UTC) - timedelta(minutes=3)
    async with auto_repair.Session() as db:
        row = await db.get(RepairPolicy, "sync")
        assert row is not None
        row.activated_at = base
        await db.commit()
    return headers, base


async def sample(base: datetime, second: int, state: str | None, age: int = 0) -> None:
    timestamp = base + timedelta(seconds=second)
    await auto_repair.evaluate(
        Snapshot(timestamp=timestamp, metrics={"services": {"sync": state}}),
        timestamp + timedelta(seconds=age),
    )


async def test_default_off_duration_unknown_recovery_and_no_replay(
    client: httpx.AsyncClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    _, base = await setup(client, monkeypatch)
    calls = []
    state = "down"

    async def runner(*args: str) -> str:
        nonlocal state
        if args[:2] == ("sv", "status"):
            return "down: sync: 2s" if state == "down" else "run: sync: (pid 1) 2s"
        calls.append(args)
        state = "up"
        return "ok"

    monkeypatch.setattr(auto_repair, "actions", ServiceActions(runner=runner))
    await sample(base, 0, "down")
    await sample(base, 10, "down")
    assert calls == []
    monkeypatch.setattr(settings, "auto_repair_enabled", True)
    await sample(base, 10, "down")
    assert calls == []
    monkeypatch.setattr(settings, "service_actions_enabled", True)
    await sample(base, 10, "down")
    await sample(base, 15, None)
    await sample(base, 20, "down")
    assert calls == []
    await sample(base, 30, "down")
    assert calls == [("sv", "-w", "1", "restart", "sync")]
    await sample(base, 30, "down")
    assert len(calls) == 1
    # Nouveau défaut après succès : nouvelle durée complète, pas celle de l'ancien arrêt.
    state = "down"
    await sample(base, 35, "down")
    assert len(calls) == 1
    await sample(base, 45, "down")
    assert len(calls) == 2
    async with auto_repair.Session() as db:
        row = await db.get(RepairPolicy, "sync")
        assert row is not None and row.last_result == "ok" and row.pending_since is None
        events = list(await db.scalars(select(Audit).where(Audit.action == "services.restart")))
        assert len(events) == 4  # intentions et résultats durables


async def test_three_attempt_budget_survives_engine_restart(
    client: httpx.AsyncClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    headers, base = await setup(client, monkeypatch)
    monkeypatch.setattr(settings, "auto_repair_enabled", True)
    monkeypatch.setattr(settings, "service_actions_enabled", True)
    calls = []

    async def runner(*args: str) -> str:
        if args[:2] == ("sv", "status"):
            return "down: sync: 2s"
        calls.append(args)
        return "ok"  # état final down, donc échec confirmé

    monkeypatch.setattr(auto_repair, "actions", ServiceActions(runner=runner))
    for second in (0, 10, 20, 30):
        await sample(base, second, "down")
    assert len(calls) == 3
    monkeypatch.setattr(auto_repair, "actions", ServiceActions(runner=runner))
    await sample(base, 40, "down")
    assert len(calls) == 3
    row = (await client.get("/api/v1/auto-repair", headers=headers)).json()["items"][0]
    assert row["last_result"] == "budget_exhausted"
    await sample(base, 50, "down")
    assert len(calls) == 3
    async with auto_repair.Session() as db:
        attempts = list(
            await db.scalars(
                select(Audit).where(Audit.action == "services.restart", Audit.status == "requested")
            )
        )
        assert len(attempts) == 3


@pytest.mark.parametrize("revoked", ["role", "inactive", "whitelist", "supervision"])
async def test_owner_or_catalog_revocation_never_restarts(
    client: httpx.AsyncClient, monkeypatch: pytest.MonkeyPatch, revoked: str
) -> None:
    _, base = await setup(client, monkeypatch)
    monkeypatch.setattr(settings, "auto_repair_enabled", True)
    monkeypatch.setattr(settings, "service_actions_enabled", True)
    await sample(base, 0, "down")
    if revoked in {"role", "inactive"}:
        async with auto_repair.Session() as db:
            user = await db.get(User, 1)
            assert user is not None
            if revoked == "role":
                user.role = "operator"
            else:
                user.is_active = False
            await db.commit()
    else:
        monkeypatch.setattr(
            settings, "managed_services" if revoked == "whitelist" else "supervised_services", ()
        )

    async def no_command(*args: str) -> str:
        raise AssertionError("Aucune commande après révocation")

    monkeypatch.setattr(auto_repair, "actions", ServiceActions(runner=no_command))
    await sample(base, 10, "down")
    async with auto_repair.Session() as db:
        row = await db.get(RepairPolicy, "sync")
        assert row is not None and row.last_result == "denied" and row.pending_since is None


async def test_stale_future_gap_and_live_state_recheck(
    client: httpx.AsyncClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    _, base = await setup(client, monkeypatch)
    monkeypatch.setattr(settings, "auto_repair_enabled", True)
    monkeypatch.setattr(settings, "service_actions_enabled", True)
    calls = []

    async def already_up(*args: str) -> str:
        calls.append(args)
        return "run: sync: (pid 1) 2s"

    monkeypatch.setattr(auto_repair, "actions", ServiceActions(runner=already_up))
    await sample(base, 0, "down", age=100)
    await sample(base, 0, "down", age=-1)
    await sample(base, 0, "down")
    await sample(base, 40, "down")  # gap remet la durée à zéro
    assert calls == []
    await sample(base, 50, "down")
    assert calls == [("sv", "status", "sync")]  # aucun restart car le vrai état est déjà up
    async with auto_repair.Session() as db:
        row = await db.get(RepairPolicy, "sync")
        assert row is not None and row.last_result == "state_changed"


async def test_policy_rbac_validation_and_disable_removed_service(
    client: httpx.AsyncClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    headers, _ = await setup(client, monkeypatch)
    assert (await client.get("/api/v1/auto-repair")).status_code == 401
    assert (
        await client.put("/api/v1/auto-repair/unknown", headers=headers, json={})
    ).status_code == 422
    assert (
        await client.put("/api/v1/auto-repair/sync", headers=headers, json={"down_duration_s": 0})
    ).status_code == 422
    monkeypatch.setattr(settings, "managed_services", ())
    disabled = await client.put(
        "/api/v1/auto-repair/sync", headers=headers, json={"enabled": False}
    )
    assert disabled.status_code == 200 and not disabled.json()["enabled"]
    async with auto_repair.Session() as db:
        user = await db.get(User, 1)
        assert user is not None
        user.role = "operator"
        await db.commit()
    assert (await client.get("/api/v1/auto-repair", headers=headers)).status_code == 200
    assert (
        await client.put("/api/v1/auto-repair/sync", headers=headers, json={})
    ).status_code == 403


async def test_cancelled_restart_records_unknown_and_consumes_sample(
    client: httpx.AsyncClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    import asyncio

    _, base = await setup(client, monkeypatch)
    monkeypatch.setattr(settings, "auto_repair_enabled", True)
    monkeypatch.setattr(settings, "service_actions_enabled", True)
    started = asyncio.Event()
    calls = []

    async def runner(*args: str) -> str:
        if args[:2] == ("sv", "status"):
            return "down: sync: 2s"
        calls.append(args)
        started.set()
        await asyncio.Event().wait()
        return ""

    monkeypatch.setattr(auto_repair, "actions", ServiceActions(runner=runner))
    await sample(base, 0, "down")
    task = asyncio.create_task(sample(base, 10, "down"))
    await started.wait()
    task.cancel()
    with pytest.raises(asyncio.CancelledError):
        await task
    async with auto_repair.Session() as db:
        row = await db.get(RepairPolicy, "sync")
        assert row is not None and row.last_result == "unknown"
        assert row.pending_since is None
    await sample(base, 10, "down")
    assert len(calls) == 1


async def test_failed_intention_commit_never_runs_command(
    client: httpx.AsyncClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    from sqlalchemy.exc import OperationalError
    from sqlalchemy.ext.asyncio import AsyncSession

    _, base = await setup(client, monkeypatch)
    monkeypatch.setattr(settings, "auto_repair_enabled", True)
    monkeypatch.setattr(settings, "service_actions_enabled", True)
    await sample(base, 0, "down")

    async def no_commit(self):
        raise OperationalError("private-query", {}, Exception("offline"))

    async def no_command(*args: str) -> str:
        raise AssertionError("Aucune commande si l'intention durable échoue")

    monkeypatch.setattr(auto_repair, "actions", ServiceActions(runner=no_command))
    monkeypatch.setattr(AsyncSession, "commit", no_commit)
    with pytest.raises(OperationalError):
        await sample(base, 10, "down")


async def test_tick_uses_latest_collector_sample(
    client: httpx.AsyncClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    from collections import deque

    from app import monitoring

    await setup(client, monkeypatch)
    monkeypatch.setattr(settings, "auto_repair_enabled", True)
    monkeypatch.setattr(settings, "service_actions_enabled", True)
    calls = []

    async def already_up(*args: str) -> str:
        calls.append(args)
        return "run: sync: (pid 1) 2s"

    monkeypatch.setattr(auto_repair, "actions", ServiceActions(runner=already_up))

    class FakeCollector:
        def __init__(self) -> None:
            self.history: deque[Snapshot] = deque()

    monkeypatch.setattr(monitoring, "collector", FakeCollector())
    await auto_repair.tick()
    now = datetime.now(UTC)
    monitoring.collector.history.append(
        Snapshot(timestamp=now - timedelta(seconds=12), metrics={"services": {"sync": "down"}})
    )
    await auto_repair.tick()
    monitoring.collector.history.append(
        Snapshot(timestamp=now, metrics={"services": {"sync": "down"}})
    )
    await auto_repair.tick()
    assert calls == [("sv", "status", "sync")]


async def test_profile_intentionally_down_suppresses_repair(
    client: httpx.AsyncClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    from app.core.database import PowerProfile

    _, base = await setup(client, monkeypatch)
    monkeypatch.setattr(settings, "auto_repair_enabled", True)
    monkeypatch.setattr(settings, "service_actions_enabled", True)
    async with auto_repair.Session() as db:
        db.add(
            PowerProfile(
                name="eco",
                is_active=True,
                workers=1,
                interval_s=30,
                pause_heavy=True,
                thermal_limit_c=60,
                service_states={"sync": "down"},
            )
        )
        await db.commit()
    calls = []

    async def no_command(*args: str) -> str:
        calls.append(args)
        return "down: sync: 2s"

    monkeypatch.setattr(auto_repair, "actions", ServiceActions(runner=no_command))
    await sample(base, 0, "down")
    await sample(base, 10, "down")
    assert calls == []
    async with auto_repair.Session() as db:
        row = await db.get(RepairPolicy, "sync")
        assert (
            row is not None
            and row.last_result == "profile_suppressed"
            and row.pending_since is None
        )


async def test_repair_revocation_during_live_state_read(
    client: httpx.AsyncClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    _, base = await setup(client, monkeypatch)
    monkeypatch.setattr(settings, "auto_repair_enabled", True)
    monkeypatch.setattr(settings, "service_actions_enabled", True)
    mutations = []

    async def runner(*args: str) -> str:
        if args[:2] == ("sv", "status"):
            async with auto_repair.Session() as db:
                row = await db.get(RepairPolicy, "sync")
                assert row is not None
                row.enabled = False
                await db.commit()
            return "down: sync: 2s"
        mutations.append(args)
        return "ok"

    monkeypatch.setattr(auto_repair, "actions", ServiceActions(runner=runner))
    await sample(base, 0, "down")
    await sample(base, 10, "down")
    assert mutations == []
    async with auto_repair.Session() as db:
        row = await db.get(RepairPolicy, "sync")
        assert row is not None and row.last_result == "denied"


async def test_delete_requires_disabled_version_and_confirmation(
    client: httpx.AsyncClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    headers, _ = await setup(client, monkeypatch)
    path = "/api/v1/auto-repair/sync"
    body = {"version": 1, "confirm": True}
    assert (await client.request("DELETE", path, headers=headers, json=body)).status_code == 409
    disabled = await client.put(path, headers=headers, json={"enabled": False})
    assert disabled.status_code == 200
    assert (await client.request("DELETE", path, headers=headers, json=body)).status_code == 409
    body["version"] = disabled.json()["version"]
    assert (
        await client.request("DELETE", path, headers=headers, json={**body, "confirm": False})
    ).status_code == 422
    assert (await client.request("DELETE", path, headers=headers, json=body)).status_code == 200
    assert (await client.get("/api/v1/auto-repair", headers=headers)).json()["items"] == []
    async with auto_repair.Session() as db:
        assert (
            await db.scalar(select(Audit).where(Audit.action == "repair.policy.delete")) is not None
        )


async def test_policy_limit_and_released_slot(
    client: httpx.AsyncClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    headers, base = await setup(client, monkeypatch)
    async with auto_repair.Session() as db:
        for index in range(7):
            db.add(
                RepairPolicy(
                    service=f"old{index}",
                    owner_id=1,
                    enabled=False,
                    version=1,
                    down_duration_s=30,
                    activated_at=base,
                )
            )
        await db.commit()
    monkeypatch.setattr(settings, "managed_services", ("sync", "new"))
    monkeypatch.setattr(settings, "supervised_services", ("sync", "new"))
    assert (
        await client.put("/api/v1/auto-repair/new", headers=headers, json={})
    ).status_code == 409
    assert (
        await client.request(
            "DELETE",
            "/api/v1/auto-repair/old0",
            headers=headers,
            json={"version": 1, "confirm": True},
        )
    ).status_code == 200
    created = await client.put("/api/v1/auto-repair/new", headers=headers, json={})
    assert created.status_code == 200 and not created.json()["enabled"]
