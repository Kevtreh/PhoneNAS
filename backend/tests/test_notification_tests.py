import asyncio
from datetime import UTC, datetime, timedelta

import httpx
import pytest
from sqlalchemy import select

from app import notification_tests as tests
from app.core.config import settings
from app.core.database import Alert, Audit, NotificationTest, User


async def admin(client: httpx.AsyncClient) -> dict[str, str]:
    login = await client.post(
        "/api/v1/auth/login", json={"username": "admin", "password": "a-long-test-password"}
    )
    return {"Authorization": "Bearer " + login.json()["access_token"]}


def enable(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(settings, "notifications_enabled", True)
    monkeypatch.setattr(settings, "notification_tests_enabled", True)
    monkeypatch.setattr(settings, "telegram_bot_token", "private-test-token")
    monkeypatch.setattr(settings, "telegram_chat_id", "private-chat")


async def test_defaults_confirmation_configuration_and_rbac(
    client: httpx.AsyncClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    headers = await admin(client)
    path = "/api/v1/notification-tests"
    assert (await client.get(path)).status_code == 401
    assert (
        await client.post(path, headers=headers, json={"channel": "telegram", "confirm": True})
    ).status_code == 403
    enable(monkeypatch)
    assert (
        await client.post(path, headers=headers, json={"channel": "telegram", "confirm": False})
    ).status_code == 422
    assert (
        await client.post(path, headers=headers, json={"channel": "shell", "confirm": True})
    ).status_code == 422
    assert (
        await client.post(
            path,
            headers=headers,
            json={"channel": "telegram", "confirm": True, "destination": "private-secret"},
        )
    ).status_code == 422
    monkeypatch.setattr(settings, "telegram_bot_token", "")
    assert (
        await client.post(path, headers=headers, json={"channel": "telegram", "confirm": True})
    ).status_code == 409
    async with tests.Session() as db:
        user = await db.get(User, 1)
        assert user is not None
        user.role = "operator"
        await db.commit()
    assert (await client.get(path, headers=headers)).status_code == 403
    assert (
        await client.post(path, headers=headers, json={"channel": "telegram", "confirm": True})
    ).status_code == 403


async def test_queue_durable_before_send_no_incident_and_cooldown(
    client: httpx.AsyncClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    enable(monkeypatch)
    headers = await admin(client)
    path = "/api/v1/notification-tests"
    response = await client.post(
        path, headers=headers, json={"channel": "telegram", "confirm": True}
    )
    assert response.status_code == 202 and response.json()["status"] == "pending"
    assert (
        await client.post(path, headers=headers, json={"channel": "telegram", "confirm": True})
    ).status_code == 429
    calls = []

    async def transport(request: httpx.Request) -> httpx.Response:
        async with tests.Session() as db:
            row = await db.get(NotificationTest, response.json()["id"])
            assert row is not None and row.status == "sending"
            assert await db.scalar(select(Alert)) is None
        calls.append(request)
        assert b"Aucun incident" in request.content
        return httpx.Response(200, json={"ok": True})

    async with httpx.AsyncClient(transport=httpx.MockTransport(transport)) as sender:
        await tests.dispatch(sender)
        await tests.dispatch(sender)
    assert len(calls) == 1
    history = (await client.get(path, headers=headers)).json()
    assert history["items"][0]["status"] == "sent"
    assert "private-" not in str(history)
    assert (
        await client.post(path, headers=headers, json={"channel": "telegram", "confirm": True})
    ).status_code == 429
    async with tests.Session() as db:
        assert (
            len(
                list(
                    await db.scalars(
                        select(Audit).where(
                            Audit.action.in_(["notifications.test", "notifications.test.result"])
                        )
                    )
                )
            )
            == 2
        )


@pytest.mark.parametrize("change", ["owner", "expired", "configuration", "flag"])
async def test_recheck_before_transport(
    client: httpx.AsyncClient, monkeypatch: pytest.MonkeyPatch, change: str
) -> None:
    enable(monkeypatch)
    headers = await admin(client)
    row = (
        await client.post(
            "/api/v1/notification-tests",
            headers=headers,
            json={"channel": "telegram", "confirm": True},
        )
    ).json()
    if change == "owner":
        async with tests.Session() as db:
            user = await db.get(User, 1)
            assert user is not None
            user.role = "reader"
            await db.commit()
    elif change == "configuration":
        monkeypatch.setattr(settings, "telegram_chat_id", "")
    elif change == "flag":
        monkeypatch.setattr(settings, "notification_tests_enabled", False)

    async def no_send(request: httpx.Request) -> httpx.Response:
        raise AssertionError("Aucun appel externe après révocation/expiration")

    now = datetime.now(UTC) + timedelta(seconds=121 if change == "expired" else 0)
    async with httpx.AsyncClient(transport=httpx.MockTransport(no_send)) as sender:
        await tests.dispatch(sender, now)
        if change == "flag":
            monkeypatch.setattr(settings, "notification_tests_enabled", True)
            await tests.dispatch(sender, now + timedelta(seconds=121))
    async with tests.Session() as db:
        delivery = await db.get(NotificationTest, row["id"])
        assert delivery is not None and delivery.status == "skipped"


async def test_unknown_crash_no_replay(
    client: httpx.AsyncClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    enable(monkeypatch)
    headers = await admin(client)
    response = await client.post(
        "/api/v1/notification-tests", headers=headers, json={"channel": "telegram", "confirm": True}
    )
    async with tests.Session() as db:
        row = await db.get(NotificationTest, response.json()["id"])
        assert row is not None
        row.status = "sending"
        row.attempted_at = datetime.now(UTC) - timedelta(seconds=121)
        await db.commit()

    async def no_send(request: httpx.Request) -> httpx.Response:
        raise AssertionError("Une issue inconnue ne doit pas être rejouée")

    async with httpx.AsyncClient(transport=httpx.MockTransport(no_send)) as sender:
        await tests.dispatch(sender)
        await tests.dispatch(sender)
    assert (await client.get("/api/v1/notification-tests", headers=headers)).json()["items"][0][
        "status"
    ] == "unknown"


async def test_cancelled_send_and_transport_error(
    client: httpx.AsyncClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    enable(monkeypatch)
    headers = await admin(client)
    row = (
        await client.post(
            "/api/v1/notification-tests",
            headers=headers,
            json={"channel": "telegram", "confirm": True},
        )
    ).json()
    started = asyncio.Event()

    async def blocking(request: httpx.Request) -> httpx.Response:
        started.set()
        await asyncio.Event().wait()
        return httpx.Response(200)

    async with httpx.AsyncClient(transport=httpx.MockTransport(blocking)) as sender:
        task = asyncio.create_task(tests.dispatch(sender))
        await started.wait()
        task.cancel()
        with pytest.raises(asyncio.CancelledError):
            await task
    async with tests.Session() as db:
        delivery = await db.get(NotificationTest, row["id"])
        assert delivery is not None and delivery.status == "unknown"
        delivery.requested_at = datetime.now(UTC) - timedelta(seconds=61)
        await db.commit()
    assert (
        await client.post(
            "/api/v1/notification-tests",
            headers=headers,
            json={"channel": "telegram", "confirm": True},
        )
    ).status_code == 202

    async def offline(request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("private-token")

    async with httpx.AsyncClient(transport=httpx.MockTransport(offline)) as sender:
        await tests.dispatch(sender)
    result = (await client.get("/api/v1/notification-tests", headers=headers)).json()
    assert result["items"][0]["status"] == "failed" and "private-token" not in str(result)


async def test_global_limit_and_pending_capacity(
    client: httpx.AsyncClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    enable(monkeypatch)
    headers = await admin(client)
    now = datetime.now(UTC)
    async with tests.Session() as db:
        db.add(User(id=2, username="other", password_hash="unused", role="admin", is_active=True))
        await db.flush()
        db.add_all(
            [
                NotificationTest(owner_id=2, channel="telegram", status="sent", requested_at=now)
                for _ in range(3)
            ]
        )
        await db.commit()
    response = await client.post(
        "/api/v1/notification-tests", headers=headers, json={"channel": "telegram", "confirm": True}
    )
    assert response.status_code == 429 and response.headers["retry-after"] == "60"
    async with tests.Session() as db:
        for row in await db.scalars(select(NotificationTest)):
            row.requested_at = now - timedelta(seconds=61)
        db.add_all(
            [
                NotificationTest(
                    owner_id=2,
                    channel="telegram",
                    status="pending",
                    requested_at=now - timedelta(seconds=61),
                )
                for _ in range(8)
            ]
        )
        await db.commit()
    assert (
        await client.post(
            "/api/v1/notification-tests",
            headers=headers,
            json={"channel": "telegram", "confirm": True},
        )
    ).status_code == 429


async def test_intention_failure_no_persistent_test(
    client: httpx.AsyncClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    from sqlalchemy.exc import OperationalError
    from sqlalchemy.ext.asyncio import AsyncSession

    enable(monkeypatch)
    headers = await admin(client)

    async def fail(self):
        raise OperationalError("private-query", {"token": "private-value"}, Exception())

    with monkeypatch.context() as patch:
        patch.setattr(AsyncSession, "commit", fail)
        response = await client.post(
            "/api/v1/notification-tests",
            headers=headers,
            json={"channel": "telegram", "confirm": True},
        )
    assert response.status_code == 503 and "private" not in response.text
    async with tests.Session() as db:
        assert await db.scalar(select(NotificationTest)) is None


@pytest.mark.parametrize("channel", ["telegram", "ntfy", "email", "sms"])
async def test_four_channels_use_fixed_diagnostic(
    client: httpx.AsyncClient, monkeypatch: pytest.MonkeyPatch, channel: str
) -> None:
    enable(monkeypatch)
    monkeypatch.setattr(settings, "ntfy_url", "https://notify.example.test/topic")
    monkeypatch.setattr(settings, "smtp_host", "smtp.example.test")
    monkeypatch.setattr(settings, "smtp_from", "nas@example.test")
    monkeypatch.setattr(settings, "smtp_to", "admin@example.test")
    monkeypatch.setattr(settings, "sms_to", "+261321234567")
    headers = await admin(client)
    calls = []

    async def send(kind: str, message: str, client: httpx.AsyncClient) -> tuple[str, str]:
        calls.append((kind, message))
        async with tests.Session() as db:
            row = await db.scalar(select(NotificationTest))
            assert row is not None and row.status == "sending"
        return "sent", "ok"

    monkeypatch.setattr(tests, "send_text", send)
    response = await client.post(
        "/api/v1/notification-tests", headers=headers, json={"channel": channel, "confirm": True}
    )
    assert response.status_code == 202 and calls == []
    async with httpx.AsyncClient(
        transport=httpx.MockTransport(lambda r: httpx.Response(200))
    ) as sender:
        await tests.dispatch(sender)
    assert calls == [(channel, tests.MESSAGE)]


async def test_timeout_is_unknown_never_retried(
    client: httpx.AsyncClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    enable(monkeypatch)
    headers = await admin(client)
    assert (
        await client.post(
            "/api/v1/notification-tests",
            headers=headers,
            json={"channel": "telegram", "confirm": True},
        )
    ).status_code == 202
    calls = []

    async def timeout(request: httpx.Request) -> httpx.Response:
        calls.append(request)
        raise httpx.ReadTimeout("private-secret")

    async with httpx.AsyncClient(transport=httpx.MockTransport(timeout)) as sender:
        await tests.dispatch(sender)
        await tests.dispatch(sender)
    history = (await client.get("/api/v1/notification-tests", headers=headers)).json()
    assert history["items"][0]["status"] == "unknown"
    assert "private-secret" not in str(history) and len(calls) == 1
