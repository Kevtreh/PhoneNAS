from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from app.core.database import Base, MetricDay, MetricHour, MetricMinute, MetricSample
from app.metric_store import history, write_samples
from app.providers.collector import Snapshot


async def test_aggregates_idempotent_weighted_and_retention(tmp_path: Path) -> None:
    engine = create_async_engine(f"sqlite+aiosqlite:///{tmp_path}/metrics.db")
    async with engine.begin() as connection:
        await connection.run_sync(Base.metadata.create_all)
    sessions = async_sessionmaker(engine, expire_on_commit=False)
    now = datetime(2026, 11, 30, 12, 0, tzinfo=UTC)
    samples = [
        Snapshot(
            timestamp=now + timedelta(seconds=i),
            metrics={
                "cpu": {"percent": value, "unavailable": None, "invalid": float("nan")},
            },
        )
        for i, value in enumerate([10, 20, 60])
    ]
    async with sessions() as db:
        await write_samples(db, samples[:2], now)
        await write_samples(db, samples[1:], now)
        await db.commit()
        assert await db.scalar(select(func.count()).select_from(MetricSample)) == 3
        for table in (MetricMinute, MetricHour, MetricDay):
            aggregate = await db.scalar(select(table))
            assert aggregate is not None
            assert aggregate.count == 3
            assert aggregate.avg == pytest.approx(30)
            assert aggregate.minimum == 10
            assert aggregate.maximum == 60
        minute = await history(db, 168, now + timedelta(seconds=5))
        hour = await history(db, 720, now + timedelta(seconds=5))
        assert minute[0]["metrics"] == {"cpu": {"percent": 30}}
        assert hour[0]["metrics"] == {"cpu": {"percent": 30}}
        await write_samples(db, [], now + timedelta(days=15))
        assert await db.scalar(select(func.count()).select_from(MetricSample)) == 0
        assert await db.scalar(select(func.count()).select_from(MetricMinute)) == 0
        assert await db.scalar(select(func.count()).select_from(MetricHour)) == 1
        await write_samples(db, [], now + timedelta(days=366))
        assert await db.scalar(select(func.count()).select_from(MetricHour)) == 0
        assert await db.scalar(select(func.count()).select_from(MetricDay)) == 1
    await engine.dispose()


async def test_rollback_keeps_no_partial_aggregates(tmp_path: Path) -> None:
    engine = create_async_engine(f"sqlite+aiosqlite:///{tmp_path}/rollback.db")
    async with engine.begin() as connection:
        await connection.run_sync(Base.metadata.create_all)
    factory = async_sessionmaker(engine)
    now = datetime.now(UTC)
    async with factory() as db:
        await write_samples(db, [Snapshot(timestamp=now, metrics={"cpu": {"value": 42}})], now)
        await db.rollback()
        assert await db.scalar(select(func.count()).select_from(MetricSample)) == 0
        assert await db.scalar(select(func.count()).select_from(MetricDay)) == 0
    await engine.dispose()
