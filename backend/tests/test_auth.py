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
