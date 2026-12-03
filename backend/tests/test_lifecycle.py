import asyncio
from collections import deque
from datetime import UTC, datetime

import httpx
import pytest
from sqlalchemy import select

from app import monitoring
from app.core.database import Metric
from app.main import app
from app.providers.collector import Snapshot


async def test_startup_and_shutdown_flush_no_orphan(
    client: httpx.AsyncClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    sampled = asyncio.Event()

    class FakeCollector:
        def __init__(self) -> None:
            self.history: deque[Snapshot] = deque(maxlen=5)

        async def sample(self) -> Snapshot:
            value = Snapshot(timestamp=datetime.now(UTC), metrics={"cpu": {"usage_percent": 10}})
            self.history.append(value)
            sampled.set()
            return value

    monkeypatch.setattr(monitoring, "collector", FakeCollector())
    async with app.router.lifespan_context(app):
        await asyncio.wait_for(sampled.wait(), 2)
    assert not any(
        task.get_name() in {"phonenas-collector", "phonenas-scheduler", "phonenas-notifications"}
        for task in asyncio.all_tasks()
    )
    async with monitoring.Session() as db:
        rows = list(await db.scalars(select(Metric)))
        assert len(rows) == 1
        assert rows[0].payload["metrics"]["cpu"]["usage_percent"] == 10
