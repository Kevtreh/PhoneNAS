from collections.abc import AsyncIterator

import httpx
import pytest
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from app.bootstrap import create_admin
from app.core import auth
from app.core.database import Base
from app.main import app


@pytest.fixture
async def client(tmp_path, monkeypatch) -> AsyncIterator[httpx.AsyncClient]:  # type: ignore[no-untyped-def]
    engine = create_async_engine(f"sqlite+aiosqlite:///{tmp_path}/test.db")
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    factory = async_sessionmaker(engine, expire_on_commit=False)
    monkeypatch.setattr(auth, "Session", factory)
    monkeypatch.setattr("app.bootstrap.Session", factory)
    monkeypatch.setattr("app.users.Session", factory)
    monkeypatch.setattr("app.audit.Session", factory)
    monkeypatch.setattr("app.services.Session", factory)
    monkeypatch.setattr("app.service_actions.Session", factory)
    auth.failures.clear()
    await create_admin("admin", "a-long-test-password")
    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=app), base_url="http://test"
    ) as c:
        yield c
    await engine.dispose()


async def test_lifecycle(client: httpx.AsyncClient) -> None:
    assert (await client.get("/api/v1/auth/me")).status_code == 401
    login = await client.post(
        "/api/v1/auth/login", json={"username": "admin", "password": "a-long-test-password"}
    )
    assert login.status_code == 200
    token = login.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}
    me = await client.get("/api/v1/auth/me", headers=headers)
    assert me.json() == {"id": 1, "username": "admin", "role": "admin"}
    old_refresh = client.cookies.get("refresh")
    assert (await client.post("/api/v1/auth/refresh")).status_code == 200
    assert client.cookies.get("refresh") != old_refresh
    assert (await client.post("/api/v1/auth/logout", headers=headers)).status_code == 204
    assert (await client.get("/api/v1/auth/me", headers=headers)).status_code == 401
    assert (await client.post("/api/v1/auth/refresh")).status_code == 401


async def test_invalid_and_lockout(client: httpx.AsyncClient) -> None:
    for _ in range(5):
        assert (
            await client.post("/api/v1/auth/login", json={"username": "admin", "password": "bad"})
        ).status_code == 401
    assert (
        await client.post(
            "/api/v1/auth/login", json={"username": "admin", "password": "a-long-test-password"}
        )
    ).status_code == 429
    assert (
        await client.get("/api/v1/auth/me", headers={"Authorization": "Bearer nonsense"})
    ).status_code == 401


async def test_bootstrap_guard(client: httpx.AsyncClient) -> None:
    with pytest.raises(ValueError):
        await create_admin("other", "a-long-test-password")
    with pytest.raises(ValueError):
        await create_admin("other", "short")


async def test_reader_forbidden(client: httpx.AsyncClient) -> None:
    from app.core.database import User

    with pytest.raises(Exception) as error:
        auth.require_admin(User(id=2, username="reader", role="reader"))
    assert error.value.status_code == 403


async def test_monitoring(client: httpx.AsyncClient, monkeypatch) -> None:  # type: ignore[no-untyped-def]
    from datetime import UTC, datetime

    from app import monitoring
    from app.providers.collector import Snapshot

    monkeypatch.setattr(monitoring, "Session", auth.Session)
    assert (await client.get("/api/v1/system/overview")).status_code == 401
    response = await client.post(
        "/api/v1/auth/login", json={"username": "admin", "password": "a-long-test-password"}
    )
    headers = {"Authorization": "Bearer " + response.json()["access_token"]}
    monitoring.collector.history.clear()
    assert (await client.get("/api/v1/system/overview", headers=headers)).status_code == 503
    sample = Snapshot(timestamp=datetime.now(UTC), metrics={"cpu": {"usage_percent": 25.0}})
    monitoring.collector.history.append(sample)
    await monitoring.flush([sample])
    assert (await client.get("/api/v1/system/overview", headers=headers)).json()["metrics"]["cpu"][
        "usage_percent"
    ] == 25.0
    rows = await client.get("/api/v1/system/metrics?hours=24", headers=headers)
    assert len(rows.json()) == 1
    assert (
        await client.get("/api/v1/system/metrics?hours=721", headers=headers)
    ).status_code == 422
    csv = await client.get("/api/v1/system/export.csv", headers=headers)
    assert "usage_percent,25.0" in csv.text
    monitoring.collector.history.clear()


async def test_sse_mock_and_services(client: httpx.AsyncClient, monkeypatch) -> None:  # type: ignore[no-untyped-def]
    from datetime import UTC, datetime

    from app import monitoring
    from app.providers.collector import Snapshot

    async def instant(seconds: float) -> None:
        return None

    monkeypatch.setattr(monitoring.asyncio, "sleep", instant)
    response = await client.post(
        "/api/v1/auth/login", json={"username": "admin", "password": "a-long-test-password"}
    )
    headers = {"Authorization": "Bearer " + response.json()["access_token"]}
    monitoring.collector.history.clear()
    sample = Snapshot(timestamp=datetime.now(UTC), metrics={"battery": {"percentage": 76}})
    monitoring.collector.history.append(sample)
    stream = await client.get("/api/v1/system/stream", headers=headers)
    assert stream.status_code == 200
    assert stream.text.count("data: ") == 6
    assert '"percentage": 76' in stream.text
    assert "text/event-stream" in stream.headers["content-type"]
    assert (await client.get("/api/v1/system/alert-status", headers=headers)).status_code == 200
    monitoring.collector.history.clear()


async def test_user_administration_and_rbac(client: httpx.AsyncClient) -> None:
    async def login_as(username: str, password: str) -> dict[str, str]:
        result = await client.post(
            "/api/v1/auth/login", json={"username": username, "password": password}
        )
        assert result.status_code == 200
        return {"Authorization": "Bearer " + result.json()["access_token"]}

    admin = await login_as("admin", "a-long-test-password")
    assert (await client.get("/api/v1/users")).status_code == 401
    result = await client.post(
        "/api/v1/users",
        headers=admin,
        json={"username": "viewer", "password": "viewer-test-password", "role": "reader"},
    )
    assert result.status_code == 201
    user_id = result.json()["id"]
    assert "password_hash" not in result.text
    assert "password" not in result.text
    assert (await client.get("/api/v1/users", headers=admin)).status_code == 200
    reader = await login_as("viewer", "viewer-test-password")
    assert (await client.get("/api/v1/users", headers=reader)).status_code == 403
    assert (
        await client.patch(f"/api/v1/users/{user_id}", headers=reader, json={"role": "admin"})
    ).status_code == 403
    assert (
        await client.patch("/api/v1/users/1", headers=admin, json={"is_active": False})
    ).status_code == 409
    assert (
        await client.patch("/api/v1/users/1", headers=admin, json={"role": "reader"})
    ).status_code == 409
    changed = await client.patch(
        f"/api/v1/users/{user_id}", headers=admin, json={"role": "operator"}
    )
    assert changed.status_code == 200
    assert (await client.get("/api/v1/auth/me", headers=reader)).status_code == 401
    operator = await login_as("viewer", "viewer-test-password")
    assert (await client.get("/api/v1/users", headers=operator)).status_code == 403
    assert (
        await client.patch(f"/api/v1/users/{user_id}", headers=admin, json={"is_active": False})
    ).status_code == 200
    assert (await client.get("/api/v1/auth/me", headers=operator)).status_code == 401
    assert (
        await client.post(
            "/api/v1/auth/login", json={"username": "viewer", "password": "viewer-test-password"}
        )
    ).status_code == 401


async def test_user_input_validation(client: httpx.AsyncClient) -> None:
    response = await client.post(
        "/api/v1/auth/login", json={"username": "admin", "password": "a-long-test-password"}
    )
    headers = {"Authorization": "Bearer " + response.json()["access_token"]}
    body = {"username": "admin", "password": "a-long-test-password", "role": "reader"}
    assert (await client.post("/api/v1/users", headers=headers, json=body)).status_code == 409
    body["username"] = "new"
    body["role"] = "superuser"
    assert (await client.post("/api/v1/users", headers=headers, json=body)).status_code == 422
    assert (
        await client.patch("/api/v1/users/999", headers=headers, json={"role": "reader"})
    ).status_code == 404
    assert (
        await client.patch("/api/v1/users/1", headers=headers, json={"password": "short"})
    ).status_code == 422


async def test_services_transition_audit_routes(client: httpx.AsyncClient, monkeypatch) -> None:  # type: ignore[no-untyped-def]
    from datetime import UTC, datetime, timedelta

    from sqlalchemy import select

    from app import monitoring, services
    from app.core.config import settings
    from app.core.database import ServiceEvent
    from app.providers.collector import Snapshot

    monkeypatch.setattr(settings, "supervised_services", ("api",))
    now = datetime.now(UTC)
    samples = [
        Snapshot(
            timestamp=now + timedelta(seconds=i),
            metrics={
                "services": {
                    "api": state,
                    "api.pid": 12 if state == "up" else None,
                    "api.uptime_s": 10,
                }
            },
        )
        for i, state in enumerate(["up", None, "down", "down", "up"])
    ]
    async with services.Session() as db:
        await services.track_services(db, samples)
        await db.commit()
        await services.track_services(db, samples)  # reprise du même lot
        await db.commit()
        events = list(await db.scalars(select(ServiceEvent).order_by(ServiceEvent.id)))
        assert [event.state for event in events] == ["up", "down", "up"]
        assert [event.previous_state for event in events] == [None, "up", "down"]
    result = await client.post(
        "/api/v1/auth/login", json={"username": "admin", "password": "a-long-test-password"}
    )
    headers = {"Authorization": "Bearer " + result.json()["access_token"]}
    monitoring.collector.history.append(samples[-1])
    try:
        response = await client.get("/api/v1/services", headers=headers)
        assert response.json()["items"][0]["pid"] == 12
        assert (await client.get("/api/v1/services/events", headers=headers)).json()[0][
            "state"
        ] == "up"
        assert (
            len((await client.get("/api/v1/services/events?before=3", headers=headers)).json()) == 2
        )
        for path in ("battery", "storage", "network"):
            assert (await client.get(f"/api/v1/system/{path}", headers=headers)).status_code == 200
    finally:
        monitoring.collector.history.clear()
    audit = await client.get("/api/v1/audit?action=login&status=ok", headers=headers)
    assert audit.status_code == 200
    assert audit.json()[0]["ip"] == "127.0.0.1"
    assert "password" not in audit.text and "token" not in audit.text
    assert (await client.get("/api/v1/audit?before=1", headers=headers)).json() == []
    assert (await client.get("/api/v1/audit")).status_code == 401


async def test_audit_reader_forbidden(client: httpx.AsyncClient) -> None:
    from app.core import auth
    from app.core.database import User

    async with auth.Session() as db:
        db.add(
            User(
                username="readonly",
                password_hash=auth.hasher.hash("test-reader-password"),
                role="reader",
            )
        )
        await db.commit()
    response = await client.post(
        "/api/v1/auth/login", json={"username": "readonly", "password": "test-reader-password"}
    )
    headers = {"Authorization": "Bearer " + response.json()["access_token"]}
    assert (await client.get("/api/v1/audit", headers=headers)).status_code == 403
    assert (await client.get("/api/v1/services", headers=headers)).status_code == 200


async def test_service_actions_safety(client: httpx.AsyncClient, monkeypatch) -> None:  # type: ignore[no-untyped-def]
    from sqlalchemy import select

    from app import service_actions
    from app.core.config import settings
    from app.core.database import Audit

    calls: list[tuple[str, ...]] = []

    async def fake(*args: str) -> str:
        calls.append(args)
        return "run: test-api: (pid 1) 2s" if args[:2] == ("sv", "status") else "ok"

    monkeypatch.setattr(service_actions, "actions", service_actions.ServiceActions(fake))
    monkeypatch.setattr(settings, "managed_services", ("test-api",))
    response = await client.post(
        "/api/v1/auth/login", json={"username": "admin", "password": "a-long-test-password"}
    )
    headers = {"Authorization": "Bearer " + response.json()["access_token"]}
    path = "/api/v1/services/test-api/actions"
    assert (await client.post(path, headers=headers, json={"action": "restart"})).status_code == 403
    assert calls == []
    monkeypatch.setattr(settings, "service_actions_enabled", True)
    assert (await client.post(path, headers=headers, json={"action": "shell"})).status_code == 422
    assert (
        await client.post(path, headers=headers, json={"action": "restart", "command": "bad"})
    ).status_code == 422
    assert (
        await client.post(
            "/api/v1/services/not-allowed/actions", headers=headers, json={"action": "start"}
        )
    ).status_code == 403
    assert calls == []
    for _ in range(3):
        assert (
            await client.post(path, headers=headers, json={"action": "restart"})
        ).status_code == 200
    assert calls == [("sv", "-w", "1", "restart", "test-api"), ("sv", "status", "test-api")] * 3
    assert (await client.post(path, headers=headers, json={"action": "restart"})).status_code == 429
    async with auth.Session() as db:
        records = list(
            await db.scalars(
                select(Audit).where(Audit.action == "services.restart").order_by(Audit.id)
            )
        )
        assert [record.status for record in records] == ["requested", "ok"] * 3
        assert all(record.ip == "127.0.0.1" for record in records)


async def test_service_action_failure_and_rbac(client: httpx.AsyncClient, monkeypatch) -> None:  # type: ignore[no-untyped-def]
    from app import service_actions
    from app.core.config import settings
    from app.core.database import User

    calls: list[tuple[str, ...]] = []

    async def offline(*args: str) -> None:
        calls.append(args)
        raise TimeoutError

    monkeypatch.setattr(service_actions, "actions", service_actions.ServiceActions(offline))
    monkeypatch.setattr(settings, "managed_services", ("test-api",))
    monkeypatch.setattr(settings, "service_actions_enabled", True)
    async with auth.Session() as db:
        for role in ("operator", "reader"):
            db.add(
                User(
                    username=role,
                    role=role,
                    password_hash=auth.hasher.hash("test-service-password"),
                )
            )
        await db.commit()
    for role, expected in (("reader", 403), ("operator", 502)):
        result = await client.post(
            "/api/v1/auth/login", json={"username": role, "password": "test-service-password"}
        )
        headers = {"Authorization": "Bearer " + result.json()["access_token"]}
        assert (
            await client.post(
                "/api/v1/services/test-api/actions", headers=headers, json={"action": "start"}
            )
        ).status_code == expected
    assert calls == [("sv", "-w", "1", "up", "test-api")]


async def test_service_action_audit_fail_closed(client: httpx.AsyncClient, monkeypatch) -> None:  # type: ignore[no-untyped-def]
    from app import service_actions
    from app.core.config import settings

    monkeypatch.setattr(settings, "managed_services", ("test-api",))
    monkeypatch.setattr(settings, "service_actions_enabled", True)
    calls = []

    async def runner(*args: str) -> str:
        calls.append(args)
        return "ok"

    def unavailable():  # type: ignore[no-untyped-def]
        raise RuntimeError("audit unavailable")

    monkeypatch.setattr(service_actions, "Session", unavailable)
    with pytest.raises(RuntimeError):
        await service_actions.ServiceActions(runner).execute("test-api", "stop", 1, None)
    assert calls == []


async def test_service_action_concurrent_and_cancel(client: httpx.AsyncClient, monkeypatch) -> None:  # type: ignore[no-untyped-def]
    import asyncio

    from fastapi import HTTPException
    from sqlalchemy import select

    from app import service_actions
    from app.core.config import settings
    from app.core.database import Audit

    monkeypatch.setattr(settings, "managed_services", ("test-api",))
    monkeypatch.setattr(settings, "service_actions_enabled", True)
    entered = asyncio.Event()

    async def runner(*args: str) -> str:
        entered.set()
        await asyncio.Event().wait()
        return "unused"

    controller = service_actions.ServiceActions(runner)
    task = asyncio.create_task(controller.execute("test-api", "restart", 1, None))
    await asyncio.wait_for(entered.wait(), 1)
    with pytest.raises(HTTPException) as error:
        await controller.execute("test-api", "restart", 1, None)
    assert error.value.status_code == 409
    task.cancel()
    with pytest.raises(asyncio.CancelledError):
        await task
    async with auth.Session() as db:
        outcomes = list(
            await db.scalars(
                select(Audit.status).where(Audit.action == "services.restart").order_by(Audit.id)
            )
        )
        assert outcomes == ["requested", "cancelled"]


async def test_concurrent_login_budget(client: httpx.AsyncClient) -> None:
    import asyncio

    responses = await asyncio.gather(
        *(
            client.post(
                "/api/v1/auth/login", json={"username": "admin", "password": "wrong-password"}
            )
            for _ in range(8)
        )
    )
    assert sum(response.status_code == 401 for response in responses) <= 5
    assert any(response.status_code == 429 for response in responses)
    assert all(response.status_code in (401, 429) for response in responses)
    assert auth.pending_logins == {}


@pytest.mark.parametrize(
    ("action", "command", "state"),
    [
        ("start", "up", "run: test-api: (pid 12) 1s"),
        ("stop", "down", "down: test-api: 1s, normally up"),
        ("restart", "restart", "run: test-api: (pid 13) 1s"),
    ],
)
async def test_service_command_mapping(
    client: httpx.AsyncClient, monkeypatch, action: str, command: str, state: str
) -> None:  # type: ignore[no-untyped-def]
    from fastapi import HTTPException

    from app import service_actions
    from app.core.config import settings

    monkeypatch.setattr(settings, "managed_services", ("test-api",))
    monkeypatch.setattr(settings, "service_actions_enabled", True)
    calls: list[tuple[str, ...]] = []

    async def fake(*args: str) -> str:
        calls.append(args)
        return state if args[:2] == ("sv", "status") else "ok"

    controller = service_actions.ServiceActions(fake)
    for _ in range(3):
        assert (await controller.execute("test-api", action, 1, None))["status"] == "ok"
    assert calls[0] == ("sv", "-w", "1", command, "test-api")
    with pytest.raises(HTTPException) as error:
        # Nouveau moteur = compteur mémoire vide mais budget conservé en base.
        await service_actions.ServiceActions(fake).execute("test-api", action, 1, None)
    assert error.value.status_code == 429
    assert len(calls) == 6
