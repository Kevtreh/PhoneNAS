from collections.abc import AsyncIterator
from pathlib import Path

import httpx
import pytest
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from app.bootstrap import create_admin
from app.core import auth
from app.core.database import Base
from app.main import app


@pytest.fixture(autouse=True)
def maintenance_cache(monkeypatch: pytest.MonkeyPatch) -> None:
    from app import maintenance_mode

    monkeypatch.setattr(maintenance_mode, "state", maintenance_mode.Cache(enabled=False))


@pytest.fixture
async def client(tmp_path, monkeypatch) -> AsyncIterator[httpx.AsyncClient]:  # type: ignore[no-untyped-def]
    engine = create_async_engine(f"sqlite+aiosqlite:///{tmp_path}/test.db")
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    factory = async_sessionmaker(engine, expire_on_commit=False)
    from app import maintenance_mode

    monkeypatch.setattr(maintenance_mode, "Session", factory)
    monkeypatch.setattr(auth, "Session", factory)
    monkeypatch.setattr("app.bootstrap.Session", factory)
    monkeypatch.setattr("app.users.Session", factory)
    monkeypatch.setattr("app.audit.Session", factory)
    monkeypatch.setattr("app.services.Session", factory)
    monkeypatch.setattr("app.advisory.Session", factory)
    monkeypatch.setattr("app.nas.Session", factory)
    monkeypatch.setattr("app.nas_uploads.Session", factory)
    monkeypatch.setattr("app.nas_shares.Session", factory)
    monkeypatch.setattr("app.nas_media.Session", factory)
    monkeypatch.setattr("app.nas_backups.Session", factory)
    monkeypatch.setattr("app.service_actions.Session", factory)
    monkeypatch.setattr("app.cleanup.Session", factory)
    monkeypatch.setattr("app.power.Session", factory)
    monkeypatch.setattr("app.scheduler.Session", factory)
    monkeypatch.setattr("app.auto_repair.Session", factory)
    monkeypatch.setattr("app.automations.Session", factory)
    monkeypatch.setattr("app.database_maintenance.Session", factory)
    monkeypatch.setattr("app.monitoring.Session", factory)
    monkeypatch.setattr("app.alert_rules.Session", factory)
    monkeypatch.setattr("app.notifications.Session", factory)
    monkeypatch.setattr("app.notification_tests.Session", factory)
    auth.failures.clear()
    await create_admin("admin", "a-long-test-password")
    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=app), base_url="http://test"
    ) as c:
        yield c
    await engine.dispose()


@pytest.fixture
async def nas_space(client: httpx.AsyncClient, tmp_path: Path, monkeypatch: pytest.MonkeyPatch):  # type: ignore[no-untyped-def]
    from app.core.config import settings

    root = tmp_path / "nas"
    root.mkdir(mode=0o700)
    monkeypatch.setattr(settings, "nas_enabled", True)
    monkeypatch.setattr(settings, "nas_roots", {"private": str(root)})
    response = await client.post(
        "/api/v1/auth/login", json={"username": "admin", "password": "a-long-test-password"}
    )
    headers = {"Authorization": "Bearer " + response.json()["access_token"]}
    yield client, headers, root


async def legacy_user_fixture(*, headers: dict[str, str], json: dict[str, str]) -> httpx.Response:
    """Historical-role fixtures only: API no longer provisions reader/operator accounts.

    Keep defensive authorization/ownership regression tests for pre-migration databases,
    without reopening those roles in the production API.
    """
    import asyncio

    from app.core.database import User

    assert headers.get("Authorization")
    async with auth.Session() as db:
        user = User(
            username=json["username"],
            password_hash=await asyncio.to_thread(auth.hasher.hash, json["password"]),
            role=json["role"],
            is_active=True,
        )
        db.add(user)
        await db.commit()
        return httpx.Response(
            201, json={"id": user.id, "username": user.username, "role": user.role}
        )
