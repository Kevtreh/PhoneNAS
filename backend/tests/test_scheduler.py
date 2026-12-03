from datetime import UTC, datetime, timedelta

import httpx
import pytest
from sqlalchemy import select

from app import scheduler
from app.core.config import settings
from app.core.database import MetricSample, ScheduledTask, TaskRun


async def auth(client: httpx.AsyncClient) -> dict[str, str]:
    response = await client.post(
        "/api/v1/auth/login", json={"username": "admin", "password": "a-long-test-password"}
    )
    return {"Authorization": "Bearer " + response.json()["access_token"]}


async def test_task_create_run_and_history(
    client: httpx.AsyncClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    headers = await auth(client)
    body = {"name": "purge-hourly", "action": "metrics.purge", "cron": "0 * * * *", "enabled": True}
    created = await client.post("/api/v1/maintenance/tasks", headers=headers, json=body)
    assert created.status_code == 201
    task_id = created.json()["id"]
    path = f"/api/v1/maintenance/tasks/{task_id}/run"
    assert (await client.post(path, headers=headers)).status_code == 403
    monkeypatch.setattr(settings, "maintenance_jobs_enabled", True)
    from fastapi import HTTPException

    with pytest.raises(HTTPException) as future:
        await scheduler.run_task(task_id, None)
    assert future.value.status_code == 409
    async with scheduler.Session() as db:
        db.add(
            MetricSample(
                ts=datetime.now(UTC) - timedelta(days=2), metric_key="cpu.usage_percent", value=42
            )
        )
        await db.commit()
    result = await client.post(path, headers=headers)
    assert result.status_code == 200 and result.json()["status"] == "ok"
    async with scheduler.Session() as db:
        assert await db.scalar(select(MetricSample)) is None
    assert (await client.post(path, headers=headers)).status_code == 429
    runs = await client.get("/api/v1/maintenance/tasks/runs/history", headers=headers)
    assert len(runs.json()) == 1 and runs.json()[0]["finished_at"] is not None
    assert (await client.get("/api/v1/maintenance/tasks", headers=headers)).json()[0][
        "enabled"
    ] is True
    body["enabled"] = False
    assert (
        await client.put(f"/api/v1/maintenance/tasks/{task_id}", headers=headers, json=body)
    ).status_code == 200
    assert (await client.post(path, headers=headers)).status_code == 404


async def test_cron_tick_and_validation(
    client: httpx.AsyncClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    headers = await auth(client)
    body = {"name": "purge", "action": "metrics.purge", "cron": "* * * * *", "enabled": True}
    created = await client.post("/api/v1/maintenance/tasks", headers=headers, json=body)
    assert created.status_code == 201
    task_id = created.json()["id"]
    async with scheduler.Session() as db:
        task = await db.get(ScheduledTask, task_id)
        assert task is not None
        task.next_run = datetime.now(UTC) - timedelta(seconds=1)
        await db.commit()
    await scheduler.tick()
    async with scheduler.Session() as db:
        assert await db.scalar(select(TaskRun)) is None
    monkeypatch.setattr(settings, "maintenance_jobs_enabled", True)
    await scheduler.tick()
    await scheduler.tick()  # pas de double exécution
    async with scheduler.Session() as db:
        assert len(list(await db.scalars(select(TaskRun)))) == 1
    body["action"] = "shell.exec"
    assert (
        await client.post("/api/v1/maintenance/tasks", headers=headers, json=body)
    ).status_code == 422
    body["action"] = "metrics.purge"
    body["cron"] = "not a cron"
    assert (
        await client.post("/api/v1/maintenance/tasks", headers=headers, json=body)
    ).status_code == 422
    assert (
        await client.get("/api/v1/maintenance/tasks/status", headers=headers)
    ).status_code == 200


async def test_scheduler_reader_and_owner_revocation(
    client: httpx.AsyncClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    from app.core import auth as authentication
    from app.core.database import User

    headers = await auth(client)
    body = {"name": "purge", "action": "metrics.purge", "cron": "0 * * * *", "enabled": True}
    task_id = (await client.post("/api/v1/maintenance/tasks", headers=headers, json=body)).json()[
        "id"
    ]
    async with scheduler.Session() as db:
        db.add(
            User(
                username="viewer",
                role="reader",
                password_hash=authentication.hasher.hash("test-viewer-password"),
            )
        )
        await db.commit()
    response = await client.post(
        "/api/v1/auth/login", json={"username": "viewer", "password": "test-viewer-password"}
    )
    viewer = {"Authorization": "Bearer " + response.json()["access_token"]}
    assert (
        await client.post("/api/v1/maintenance/tasks", headers=viewer, json=body)
    ).status_code == 403
    assert (
        await client.post(f"/api/v1/maintenance/tasks/{task_id}/run", headers=viewer)
    ).status_code == 403
    monkeypatch.setattr(settings, "maintenance_jobs_enabled", True)
    async with scheduler.Session() as db:
        owner = await db.get(User, 1)
        assert owner is not None
        owner.is_active = False
        await db.commit()
    from fastapi import HTTPException

    with pytest.raises(HTTPException) as denied:
        await scheduler.run_task(task_id, None)
    assert denied.value.status_code == 403
    async with scheduler.Session() as db:
        assert await db.scalar(select(TaskRun)) is None


async def test_validation_does_not_echo_unknown_key(client: httpx.AsyncClient) -> None:
    headers = await auth(client)
    secret_key = "private-credential-as-an-unknown-field"
    response = await client.post(
        "/api/v1/maintenance/tasks",
        headers=headers,
        json={
            "name": "job",
            "action": "metrics.purge",
            "cron": "0 * * * *",
            secret_key: "private-value",
        },
    )
    assert response.status_code == 422
    assert secret_key not in response.text and "private-value" not in response.text


async def test_sqlite_optimize_audit_and_thermal_guard(
    client: httpx.AsyncClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    from app.core.database import Audit

    headers = await auth(client)
    body = {"name": "optimize", "action": "database.optimize", "cron": "0 3 * * *", "enabled": True}
    created = await client.post("/api/v1/maintenance/tasks", headers=headers, json=body)
    assert created.status_code == 201
    task_id = created.json()["id"]
    path = f"/api/v1/maintenance/tasks/{task_id}/run"
    assert (await client.post(path, headers=headers)).status_code == 403
    monkeypatch.setattr(settings, "maintenance_jobs_enabled", True)
    monkeypatch.setattr(scheduler, "heavy_allowed", lambda: False)
    assert (await client.post(path, headers=headers)).status_code == 423
    monkeypatch.setattr(scheduler, "heavy_allowed", lambda: True)
    result = await client.post(path, headers=headers)
    assert result.status_code == 200 and result.json()["status"] == "ok"
    async with scheduler.Session() as db:
        actions = list(await db.scalars(select(Audit).where(Audit.target == f"task:{task_id}")))
        assert any(row.action == "tasks.run" and row.status == "requested" for row in actions)
        assert any(row.status == "ok" for row in actions)
    assert (await client.post(path, headers=headers)).status_code == 429


async def test_managed_logs_named_action(
    client: httpx.AsyncClient, monkeypatch: pytest.MonkeyPatch, tmp_path
) -> None:
    import logging

    from app import managed_logs

    headers = await auth(client)
    root = tmp_path / "logs"
    root.mkdir(mode=0o700)
    monkeypatch.setattr(settings, "managed_log_directory", str(root))
    monkeypatch.setattr(settings, "maintenance_jobs_enabled", True)
    monkeypatch.setattr(scheduler, "heavy_allowed", lambda: True)
    managed_logs.start()
    try:
        assert managed_logs.handler is not None
        managed_logs.handler.handle(
            logging.LogRecord("app", logging.WARNING, "", 0, "private-message", (), None)
        )
        created = await client.post(
            "/api/v1/maintenance/tasks",
            headers=headers,
            json={"name": "rotate", "action": "logs.rotate", "cron": "0 0 * * *", "enabled": True},
        )
        assert created.status_code == 201
        response = await client.post(
            f"/api/v1/maintenance/tasks/{created.json()['id']}/run", headers=headers
        )
        assert response.json()["status"] == "ok"
        assert len(list(root.glob("phonenas.*.log"))) == 1
        assert (root / "phonenas.log").read_text() == ""
    finally:
        managed_logs.stop()
