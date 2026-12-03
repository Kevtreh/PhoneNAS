import os
import time
from datetime import UTC, datetime, timedelta
from pathlib import Path

import httpx
import pytest
from sqlalchemy import select

from app import alert_rules, automations, maintenance_mode, power
from app.cleanup import Cleanup
from app.core.config import settings
from app.core.database import Alert, AlertRule, Audit, Automation, AutomationRun, PowerProfile, User
from app.providers.collector import Snapshot
from app.service_actions import ServiceActions


async def setup(
    client: httpx.AsyncClient,
    monkeypatch: pytest.MonkeyPatch,
    kind: str = "power.eco",
    target: str = "",
) -> tuple[dict[str, str], int, datetime]:
    monkeypatch.setattr(settings, "automations_enabled", True)
    monkeypatch.setattr(power, "policy", power.Policy())
    async with power.Session() as db:
        db.add_all(
            [
                PowerProfile(
                    name=name,
                    interval_s=10,
                    workers=4,
                    pause_heavy=False,
                    thermal_limit_c=60,
                    is_active=name == "balanced",
                )
                for name in ("performance", "balanced", "eco")
            ]
        )
        await db.commit()
    login = await client.post(
        "/api/v1/auth/login", json={"username": "admin", "password": "a-long-test-password"}
    )
    headers = {"Authorization": "Bearer " + login.json()["access_token"]}
    rule = await client.post(
        "/api/v1/alerts/rules",
        headers=headers,
        json={"name": "cpu", "metric_key": "cpu.usage_percent", "threshold": 50, "enabled": True},
    )
    rule_id = rule.json()["id"]
    saved = await client.put(
        f"/api/v1/automations/{rule_id}",
        headers=headers,
        json={"kind": kind, "target": target, "enabled": True, "cooldown_s": 60},
    )
    assert saved.status_code == 200, saved.text
    base = datetime.now(UTC) - timedelta(seconds=20)
    async with automations.Session() as db:
        row = await db.get(AlertRule, rule_id)
        policy = await db.get(Automation, rule_id)
        assert row is not None and policy is not None
        row.activated_at = policy.activated_at = base
        await db.commit()
    return headers, rule_id, base


async def fire(base: datetime, value: float = 80, second: int = 0) -> None:
    now = base + timedelta(seconds=second)
    async with alert_rules.lock, alert_rules.Session() as db:
        await alert_rules.evaluate_batch(
            db, [Snapshot(timestamp=now, metrics={"cpu": {"usage_percent": value}})], now
        )
        await db.commit()


async def test_profile_action_once_per_episode_durable_and_cooldown(
    client: httpx.AsyncClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    headers, _, base = await setup(client, monkeypatch)
    await fire(base)
    async with automations.Session() as db:
        run = await db.scalar(select(AutomationRun))
        eco = await db.get(PowerProfile, "eco")
        assert run is not None and run.status == "pending" and eco is not None and not eco.is_active
    await automations.tick()
    await automations.tick()
    await fire(base, second=5)
    await automations.tick()
    rows = (await client.get("/api/v1/automations/runs", headers=headers)).json()
    assert len(rows) == 1 and rows[0]["status"] == "ok"
    async with automations.Session() as db:
        eco = await db.get(PowerProfile, "eco")
        assert eco is not None and eco.is_active
        assert (
            await db.scalar(
                select(Audit).where(Audit.action == "automations.run", Audit.status == "requested")
            )
            is not None
        )
    await fire(base, 1, 10)
    await fire(base, 80, 15)
    assert len((await client.get("/api/v1/automations/runs", headers=headers)).json()) == 1


@pytest.mark.parametrize(
    "change", ["ack", "rule", "policy", "owner", "stale", "maintenance", "fingerprint"]
)
async def test_revalidate_before_effect(
    client: httpx.AsyncClient, monkeypatch: pytest.MonkeyPatch, change: str
) -> None:
    _, rule_id, base = await setup(client, monkeypatch)
    await fire(base)
    async with automations.Session() as db:
        rule = await db.get(AlertRule, rule_id)
        config = await db.get(Automation, rule_id)
        alert = await db.scalar(select(Alert))
        assert rule is not None and config is not None and alert is not None
        if change == "ack":
            alert.status = "acknowledged"
        elif change == "rule":
            rule.version += 1
        elif change == "policy":
            config.version += 1
        elif change == "owner":
            user = await db.get(User, 1)
            assert user is not None
            user.role = "operator"
        elif change == "stale":
            rule.last_sample_at = base - timedelta(minutes=5)
        elif change == "fingerprint":
            profile = await db.get(PowerProfile, "eco")
            assert profile is not None
            profile.workers = 2
        await db.commit()
    if change == "maintenance":
        maintenance_mode.state.enabled = True
    await automations.tick()
    async with automations.Session() as db:
        eco = await db.get(PowerProfile, "eco")
        run = await db.scalar(select(AutomationRun))
        assert eco is not None and not eco.is_active
        assert run is not None and run.status == (
            "pending" if change == "maintenance" else "skipped"
        )


async def test_restart_whitelist_and_crash_no_replay(
    client: httpx.AsyncClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(settings, "managed_services", ("sync",))
    monkeypatch.setattr(settings, "service_actions_enabled", True)
    headers, _, base = await setup(client, monkeypatch, "service.restart", "sync")
    calls = []

    async def runner(*args: str) -> str:
        if args[:2] == ("sv", "status"):
            return "run: sync: (pid 1) 2s"
        calls.append(args)
        return "ok"

    monkeypatch.setattr(automations, "actions", ServiceActions(runner=runner))
    await fire(base)
    await automations.tick()
    assert calls == [("sv", "-w", "1", "restart", "sync")]
    async with automations.Session() as db:
        row = await db.scalar(select(AutomationRun))
        assert row is not None
        row.status = "running"
        await db.commit()
    await automations.tick()
    assert len(calls) == 1
    assert (await client.get("/api/v1/automations/runs", headers=headers)).json()[0][
        "status"
    ] == "unknown"


async def test_cleanup_requires_preview_and_explicit_confirmation(
    client: httpx.AsyncClient, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    root = tmp_path / "cache"
    root.mkdir()
    target = root / "old.tmp"
    target.write_text("discardable test data")
    os.utime(target, (time.time() - 3 * 86400,) * 2)
    monkeypatch.setattr(settings, "cleanup_roots", {"cache": str(root)})
    monkeypatch.setattr(settings, "cleanup_enabled", True)
    monkeypatch.setattr(automations, "cleanup", Cleanup())
    headers, _, base = await setup(client, monkeypatch, "cleanup", "cache")
    await fire(base)
    await automations.tick()
    run = (await client.get("/api/v1/automations/runs", headers=headers)).json()[0]
    assert run["status"] == "awaiting_confirmation" and target.exists()
    preview = await client.post(f"/api/v1/automations/runs/{run['id']}/preview", headers=headers)
    assert preview.status_code == 200 and target.exists()
    assert preview.json()["files"][0]["name"] == "old.tmp"
    response = await client.post(
        f"/api/v1/automations/runs/{run['id']}/confirm",
        headers=headers,
        json={"token": preview.json()["token"], "confirm": True},
    )
    assert response.status_code == 200 and not target.exists()
    assert (
        await client.post(
            f"/api/v1/automations/runs/{run['id']}/confirm",
            headers=headers,
            json={"token": preview.json()["token"], "confirm": True},
        )
    ).status_code == 409


async def test_off_rbac_and_closed_catalog(
    client: httpx.AsyncClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    headers, rule_id, base = await setup(client, monkeypatch)
    monkeypatch.setattr(settings, "automations_enabled", False)
    await fire(base)
    assert (await client.get("/api/v1/automations/runs", headers=headers)).json() == []
    assert (
        await client.put(
            f"/api/v1/automations/{rule_id}",
            headers=headers,
            json={"kind": "shell.exec", "target": "sh"},
        )
    ).status_code == 422
    assert (
        await client.put(
            f"/api/v1/automations/{rule_id}",
            headers=headers,
            json={"kind": "service.restart", "target": "unknown"},
        )
    ).status_code == 422
    async with automations.Session() as db:
        user = await db.get(User, 1)
        assert user is not None
        user.role = "reader"
        await db.commit()
    assert (await client.get("/api/v1/automations", headers=headers)).status_code == 403
    assert (
        await client.put(
            f"/api/v1/automations/{rule_id}", headers=headers, json={"kind": "power.eco"}
        )
    ).status_code == 403
