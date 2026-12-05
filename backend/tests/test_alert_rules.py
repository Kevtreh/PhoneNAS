from datetime import UTC, datetime, timedelta

import httpx
import pytest
from sqlalchemy import select

from app import alert_rules, notifications
from app.core.config import settings
from app.core.database import Alert, AlertRule, NotificationDelivery, User
from app.providers.collector import Snapshot


async def rule(client: httpx.AsyncClient, **values: object) -> tuple[int, dict[str, str], datetime]:
    login = await client.post(
        "/api/v1/auth/login", json={"username": "admin", "password": "a-long-test-password"}
    )
    headers = {"Authorization": "Bearer " + login.json()["access_token"]}
    body: dict[str, object] = {
        "name": "cpu-rule",
        "metric_key": "cpu.usage_percent",
        "threshold": 50,
        "duration_s": 0,
        "cooldown_s": 60,
        "channels": ["telegram"],
        "enabled": True,
    }
    body.update(values)
    response = await client.post("/api/v1/alerts/rules", headers=headers, json=body)
    assert response.status_code == 201, response.text
    rule_id = response.json()["id"]
    base = datetime.now(UTC).replace(microsecond=0) - timedelta(minutes=5)
    async with alert_rules.Session() as db:
        row = await db.get(AlertRule, rule_id)
        assert row is not None
        row.activated_at = base
        await db.commit()
    return rule_id, headers, base


async def evaluate(
    base: datetime, points: list[tuple[int, float | None]], now: int | None = None
) -> None:
    samples = [
        Snapshot(
            timestamp=base + timedelta(seconds=second), metrics={"cpu": {"usage_percent": value}}
        )
        for second, value in points
    ]
    async with alert_rules.lock, alert_rules.Session() as db:
        await alert_rules.evaluate_batch(
            db, samples, base + timedelta(seconds=now if now is not None else points[-1][0])
        )
        await db.commit()


async def test_episode_duration_unknown_resolve_and_ack(client: httpx.AsyncClient) -> None:
    rule_id, headers, base = await rule(client, duration_s=10)
    await evaluate(base, [(0, 60), (5, None), (10, 60)])
    assert (await client.get("/api/v1/alerts", headers=headers)).json() == []
    await evaluate(base, [(20, 70)])
    alerts = (await client.get("/api/v1/alerts", headers=headers)).json()
    assert len(alerts) == 1 and alerts[0]["status"] == "open"
    alert_id = alerts[0]["id"]
    await evaluate(base, [(25, None)])
    assert (await client.get("/api/v1/alerts", headers=headers)).json()[0]["status"] == "open"
    acknowledged = await client.post(f"/api/v1/alerts/{alert_id}/ack", headers=headers)
    assert acknowledged.json()["status"] == "acknowledged" and acknowledged.json()["acked_by"] == 1
    await evaluate(base, [(30, 20)])
    ended = (await client.get("/api/v1/alerts", headers=headers)).json()[0]
    assert ended["resolution_reason"] == "condition_cleared"
    await evaluate(base, [(20, 70)])  # replay historique ignoré
    assert len((await client.get("/api/v1/alerts", headers=headers)).json()) == 1
    assert (await client.post(f"/api/v1/alerts/{alert_id}/ack", headers=headers)).status_code == 409
    assert (await client.get("/api/v1/alerts/rules", headers=headers)).json()[0]["id"] == rule_id


@pytest.mark.parametrize(
    ("operator", "value"), [("gt", 51), ("ge", 50), ("lt", 49), ("le", 50), ("eq", 50), ("ne", 49)]
)
async def test_closed_operators(client: httpx.AsyncClient, operator: str, value: float) -> None:
    _, headers, base = await rule(client, operator=operator)
    await evaluate(base, [(0, value)])
    assert len((await client.get("/api/v1/alerts", headers=headers)).json()) == 1


async def test_gap_resets_duration_and_nan_unknown(client: httpx.AsyncClient) -> None:
    _, headers, base = await rule(client, duration_s=20)
    await evaluate(base, [(0, 80), (40, 80), (50, float("nan")), (60, 80), (80, 80)])
    rows = (await client.get("/api/v1/alerts", headers=headers)).json()
    assert len(rows) == 1 and rows[0]["opened_at"].startswith(
        (base + timedelta(seconds=80)).isoformat()[:19]
    )


async def test_outbox_committed_before_http_and_durable_cooldown(
    client: httpx.AsyncClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(settings, "notifications_enabled", True)
    monkeypatch.setattr(settings, "telegram_bot_token", "test-token-private")
    monkeypatch.setattr(settings, "telegram_chat_id", "test-chat")
    _, headers, base = await rule(client)
    await evaluate(base, [(0, 80)])
    requests = []

    async def handler(request: httpx.Request) -> httpx.Response:
        async with notifications.Session() as db:
            delivery = await db.scalar(
                select(NotificationDelivery).where(NotificationDelivery.status == "sending")
            )
            assert delivery is not None and delivery.status == "sending"
        requests.append(request)
        return httpx.Response(200, json={"ok": True})

    async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as transport:
        await notifications.dispatch(transport, base)
        await notifications.dispatch(transport, base)
        assert len(requests) == 1
        await evaluate(base, [(20, 80), (40, 80), (59, 80)])
        assert len((await client.get("/api/v1/alerts/deliveries", headers=headers)).json()) == 1
        await evaluate(base, [(60, 80)])
        await notifications.dispatch(transport, base + timedelta(seconds=60))
        assert len(requests) == 2
    history = (await client.get("/api/v1/alerts/deliveries", headers=headers)).json()
    assert all(row["status"] == "sent" for row in history)
    assert "test-token-private" not in str(history) and "test-chat" not in str(history)


async def test_acknowledged_before_send_no_http(
    client: httpx.AsyncClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(settings, "notifications_enabled", True)
    _, headers, base = await rule(client)
    await evaluate(base, [(0, 70)])
    alert_id = (await client.get("/api/v1/alerts", headers=headers)).json()[0]["id"]
    await client.post(f"/api/v1/alerts/{alert_id}/ack", headers=headers)

    def unexpected(request: httpx.Request) -> httpx.Response:
        raise AssertionError("Aucun réseau après acquittement")

    async with httpx.AsyncClient(transport=httpx.MockTransport(unexpected)) as transport:
        await notifications.dispatch(transport, base)
    rows = (await client.get("/api/v1/alerts/deliveries", headers=headers)).json()
    assert rows[0]["status"] == "skipped" and rows[0]["result_code"] == "alert_not_open"
    await evaluate(base, [(20, 70)])
    assert len((await client.get("/api/v1/alerts/deliveries", headers=headers)).json()) == 1


async def test_quiet_hours_cross_midnight_and_normal_closes_pending(
    client: httpx.AsyncClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(settings, "notifications_enabled", True)
    rule_id, headers, base = await rule(client, quiet_start=22, quiet_end=6)
    async with alert_rules.Session() as db:
        row = await db.get(AlertRule, rule_id)
        assert row is not None
        assert alert_rules.quiet(row, base.replace(hour=23))
        assert alert_rules.quiet(row, base.replace(hour=5))
        assert not alert_rules.quiet(row, base.replace(hour=12))
        # Silence commençant à l'heure simulée courante.
        row.quiet_start, row.quiet_end = base.hour, (base.hour + 1) % 24
        await db.commit()
    await evaluate(base, [(0, 70)])
    assert (await client.get("/api/v1/alerts/deliveries", headers=headers)).json() == []
    await evaluate(base, [(10, 10)])
    assert (await client.get("/api/v1/alerts", headers=headers)).json()[0]["status"] == "resolved"


async def test_edit_closes_old_episode_and_owner_revocation(client: httpx.AsyncClient) -> None:
    rule_id, headers, base = await rule(client)
    await evaluate(base, [(0, 80)])
    body = {
        "name": "cpu-rule",
        "metric_key": "cpu.usage_percent",
        "threshold": 90,
        "enabled": False,
    }
    result = await client.put(f"/api/v1/alerts/rules/{rule_id}", headers=headers, json=body)
    assert result.json()["version"] == 2
    episode = (await client.get("/api/v1/alerts", headers=headers)).json()[0]
    assert episode["threshold"] == 50 and episode["resolution_reason"] == "rule_changed"
    async with alert_rules.Session() as db:
        row = await db.get(AlertRule, rule_id)
        owner = await db.get(User, 1)
        assert row and owner
        row.enabled = True
        row.activated_at = base
        owner.is_active = False
        await db.commit()
    await evaluate(base, [(20, 100)])
    async with alert_rules.Session() as db:
        assert len(list(await db.scalars(select(Alert)))) == 1


@pytest.mark.parametrize(
    "changes",
    [
        {"operator": "eval"},
        {"quiet_start": 22},
        {"quiet_start": 2, "quiet_end": 2},
        {"channels": ["telegram", "telegram"]},
        {"channels": ["arbitrary-url"]},
        {"cooldown_s": 0},
    ],
)
async def test_rule_invalid_inputs(client: httpx.AsyncClient, changes: dict[str, object]) -> None:
    _, headers, _ = await rule(client)
    body = {"name": "bad", "metric_key": "cpu.usage_percent", "threshold": 5, **changes}
    assert (
        await client.post("/api/v1/alerts/rules", headers=headers, json=body)
    ).status_code == 422


async def test_reader_rbac_and_global_off(client: httpx.AsyncClient) -> None:
    _, _, base = await rule(client)
    await evaluate(base, [(0, 80)])
    async with alert_rules.Session() as db:
        from app.core.auth import hasher

        db.add(
            User(
                username="viewer", role="reader", password_hash=hasher.hash("test-reader-password")
            )
        )
        await db.commit()
        assert await db.scalar(select(NotificationDelivery)) is None
    login = await client.post(
        "/api/v1/auth/login", json={"username": "viewer", "password": "test-reader-password"}
    )
    headers = {"Authorization": "Bearer " + login.json()["access_token"]}
    assert (await client.get("/api/v1/alerts", headers=headers)).status_code == 200
    assert (
        await client.post(
            "/api/v1/alerts/rules",
            headers=headers,
            json={"name": "x", "metric_key": "cpu.usage_percent", "threshold": 1},
        )
    ).status_code == 403
    assert (await client.post("/api/v1/alerts/1/ack", headers=headers)).status_code == 403
    assert (await client.get("/api/v1/alerts/channels", headers=headers)).json()["enabled"] is False


async def test_ntfy_no_redirect_and_no_secret_in_logs(
    client: httpx.AsyncClient, monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
) -> None:
    import logging

    monkeypatch.setattr(settings, "ntfy_url", "https://notify.example.test/topic")
    monkeypatch.setattr(settings, "ntfy_token", "private-ntfy-token")
    seen = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(request)
        assert request.headers["authorization"] == "Bearer private-ntfy-token"
        return httpx.Response(302, headers={"Location": "https://unapproved.example.test/"})

    caplog.set_level(logging.INFO, logger="httpx")
    async with httpx.AsyncClient(
        transport=httpx.MockTransport(handler), follow_redirects=True
    ) as transport:
        assert await notifications.send("ntfy", 1, transport) == ("failed", "http_error")
    assert len(seen) == 1
    assert "private-ntfy-token" not in caplog.text and "notify.example.test" not in caplog.text
    async with httpx.AsyncClient(
        transport=httpx.MockTransport(lambda r: httpx.Response(200))
    ) as transport:
        assert await notifications.send("ntfy", 1, transport) == ("sent", "ok")
    monkeypatch.setattr(settings, "ntfy_url", "http://unsafe.example.test/topic")

    def no_http(request: httpx.Request) -> httpx.Response:
        raise AssertionError("URL refusée sans réseau")

    async with httpx.AsyncClient(transport=httpx.MockTransport(no_http)) as transport:
        assert await notifications.send("ntfy", 1, transport) == ("failed", "unconfigured")
        assert await notifications.send("telegram", 1, transport) == ("failed", "unconfigured")
        assert await notifications.send("unknown", 1, transport) == ("failed", "unconfigured")


async def test_failure_and_unknown_outcome(
    client: httpx.AsyncClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(settings, "notifications_enabled", True)
    monkeypatch.setattr(settings, "telegram_bot_token", "private-test-token")
    monkeypatch.setattr(settings, "telegram_chat_id", "test-chat")
    _, headers, base = await rule(client)
    await evaluate(base, [(0, 80)])
    requests = []

    def offline(request: httpx.Request) -> httpx.Response:
        requests.append(request)
        raise httpx.ConnectError("must-not-leak-private-test-token")

    async with httpx.AsyncClient(transport=httpx.MockTransport(offline)) as transport:
        await notifications.dispatch(transport, base)
        await notifications.dispatch(transport, base)
    assert len(requests) == 1
    rows = (await client.get("/api/v1/alerts/deliveries", headers=headers)).json()
    assert rows[0]["status"] == "failed" and rows[0]["result_code"] == "transport_error"
    assert "private-test-token" not in str(rows)
    async with notifications.Session() as db:
        delivery = await db.get(NotificationDelivery, rows[0]["id"])
        assert delivery is not None
        delivery.status = "sending"
        delivery.attempted_at = base - timedelta(seconds=121)
        await db.commit()
    async with httpx.AsyncClient(transport=httpx.MockTransport(offline)) as transport:
        await notifications.dispatch(transport, base)
    assert len(requests) == 1
    assert (await client.get("/api/v1/alerts/deliveries", headers=headers)).json()[0][
        "status"
    ] == "unknown"


async def test_transaction_rollback_future_and_invalid_rule(client: httpx.AsyncClient) -> None:
    rule_id, headers, base = await rule(client)
    sample = Snapshot(timestamp=base, metrics={"cpu": {"usage_percent": 80}})
    async with alert_rules.lock, alert_rules.Session() as db:
        await alert_rules.evaluate_batch(db, [sample], base)
        await db.rollback()
    assert (await client.get("/api/v1/alerts", headers=headers)).json() == []
    await evaluate(base, [(10, 80)], now=0)  # donnée future ignorée
    assert (await client.get("/api/v1/alerts", headers=headers)).json() == []
    async with alert_rules.Session() as db:
        row = await db.get(AlertRule, rule_id)
        assert row is not None
        row.operator = "exec"
        await db.commit()
    await evaluate(base, [(20, 80)])
    async with alert_rules.Session() as db:
        row = await db.get(AlertRule, rule_id)
        assert row is not None and row.observed_state == "invalid"


async def test_disabled_owner_and_resolved_queue_skip(
    client: httpx.AsyncClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(settings, "notifications_enabled", True)
    _, headers, base = await rule(client)
    await evaluate(base, [(0, 80)])
    alert_id = (await client.get("/api/v1/alerts", headers=headers)).json()[0]["id"]
    resolved = await client.post(f"/api/v1/alerts/{alert_id}/resolve", headers=headers)
    assert resolved.json()["resolution_reason"] == "manual"

    def no_http(request: httpx.Request) -> httpx.Response:
        raise AssertionError("Aucun réseau pour alerte résolue")

    async with httpx.AsyncClient(transport=httpx.MockTransport(no_http)) as transport:
        await notifications.dispatch(transport, base)
    assert (await client.get("/api/v1/alerts/deliveries", headers=headers)).json()[0][
        "status"
    ] == "skipped"
    assert (await client.get("/api/v1/alerts?before=1", headers=headers)).json() == []
    assert (await client.get("/api/v1/alerts/deliveries?before=1", headers=headers)).json() == []


@pytest.mark.parametrize(
    ("op", "trigger", "band", "clear"),
    [
        ("ge", 50, 46, 44),
        ("gt", 51, 46, 45),
        ("le", 50, 54, 56),
        ("lt", 49, 54, 55),
    ],
)
async def test_hysteresis_episode_boundaries(
    client: httpx.AsyncClient, op: str, trigger: float, band: float, clear: float
) -> None:
    _, headers, base = await rule(client, operator=op, hysteresis=5)
    await evaluate(base, [(0, band)])
    assert (await client.get("/api/v1/alerts", headers=headers)).json() == []
    await evaluate(base, [(10, trigger), (20, band)])
    rows = (await client.get("/api/v1/alerts?status=open&severity=warning", headers=headers)).json()
    assert len(rows) == 1
    await evaluate(base, [(30, clear)])
    assert (await client.get("/api/v1/alerts?status=open", headers=headers)).json() == []
    assert len((await client.get("/api/v1/alerts?status=resolved", headers=headers)).json()) == 1
    assert (await client.get("/api/v1/alerts?severity=critical", headers=headers)).json() == []
    assert (await client.get("/api/v1/alerts?status=invalid", headers=headers)).status_code == 422


@pytest.mark.parametrize(
    "values",
    [{"hysteresis": -1}, {"hysteresis": 2, "operator": "eq"}, {"hysteresis": 2, "operator": "ne"}],
)
async def test_invalid_hysteresis(client: httpx.AsyncClient, values: dict[str, object]) -> None:
    _, headers, _ = await rule(client)
    body = {"name": "invalid", "metric_key": "cpu.usage_percent", "threshold": 50, **values}
    assert (
        await client.post("/api/v1/alerts/rules", headers=headers, json=body)
    ).status_code == 422


async def test_group_multiple_rules_per_channel(
    client: httpx.AsyncClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(settings, "notifications_enabled", True)
    monkeypatch.setattr(settings, "telegram_bot_token", "private-test-token")
    monkeypatch.setattr(settings, "telegram_chat_id", "chat")
    _, headers, base = await rule(client, name="first")
    await rule(client, name="second")
    await evaluate(base, [(0, 80), (10, 80)])
    requests = []

    async def transport(request: httpx.Request) -> httpx.Response:
        requests.append(request)
        async with notifications.Session() as db:
            deliveries = list(await db.scalars(select(NotificationDelivery)))
            assert len(deliveries) == 2 and all(row.status == "sending" for row in deliveries)
        return httpx.Response(200, json={"ok": True})

    async with httpx.AsyncClient(transport=httpx.MockTransport(transport)) as client_http:
        await notifications.dispatch(client_http, base + timedelta(seconds=10))
    assert len(requests) == 1 and b"alertes 1, 2 actives" in requests[0].content
    rows = (await client.get("/api/v1/alerts/deliveries", headers=headers)).json()
    assert len(rows) == 2 and all(row["status"] == "sent" for row in rows)


async def test_critical_bypasses_quiet_hours(
    client: httpx.AsyncClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(settings, "notifications_enabled", True)
    _, headers, base = await rule(client, severity="critical", quiet_start=0, quiet_end=23)
    await evaluate(base, [(0, 80)])
    rows = (await client.get("/api/v1/alerts/deliveries", headers=headers)).json()
    assert len(rows) == 1
