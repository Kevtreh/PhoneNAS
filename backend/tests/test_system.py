import asyncio
from pathlib import Path

import pytest

from app.providers.collector import Collector, collect_one
from app.providers.system import CpuProvider, MemoryProvider, StorageProvider, UptimeProvider


async def test_memory(tmp_path: Path) -> None:
    (tmp_path / "meminfo").write_text("MemTotal: 100 kB\nMemAvailable: 40 kB\nCached: 5 kB\nbad\n")
    provider = MemoryProvider(tmp_path)
    assert provider.available()
    data = await provider.collect()
    assert data["used_bytes"] == 60 * 1024
    assert data["swap_total_bytes"] is None


async def test_cpu_deltas(tmp_path: Path) -> None:
    stat = tmp_path / "stat"
    stat.write_text("cpu 10 0 0 90 0 0 0 0\ncpu0 10 0 0 90\n")
    provider = CpuProvider(tmp_path)
    assert provider.available()
    assert (await provider.collect())["usage_percent"] is None
    stat.write_text("cpu 20 0 0 100 0 0 0 0\ncpu0 20 0 0 100\n")
    assert (await provider.collect())["usage_percent"] == 50
    stat.write_text("cpu broken\n")
    assert (await provider.collect())["usage_percent"] is None


async def test_missing_sources(tmp_path: Path) -> None:
    for provider in (MemoryProvider(tmp_path), CpuProvider(tmp_path), UptimeProvider(tmp_path)):
        assert not provider.available()
        assert all(v is None for v in (await provider.collect()).values())
    provider = StorageProvider(tmp_path / "missing")
    assert not provider.available()
    assert (await provider.collect())["total_bytes"] is None


async def test_storage_and_uptime(tmp_path: Path) -> None:
    provider = StorageProvider(tmp_path)
    assert provider.available()
    assert (await provider.collect())["total_bytes"] is not None
    (tmp_path / "uptime").write_text("42.5 123.4")
    uptime = UptimeProvider(tmp_path)
    assert uptime.available()
    assert (await uptime.collect())["seconds"] == 42.5
    (tmp_path / "uptime").write_text("invalid")
    assert (await uptime.collect())["seconds"] is None


class Broken:
    name = "broken"
    timeout_s = 0.01

    def available(self) -> bool:
        return True

    async def collect(self) -> dict[str, int]:
        raise PermissionError


class Slow(Broken):
    name = "slow"

    async def collect(self) -> dict[str, int]:
        await asyncio.sleep(10)
        return {"value": 1}


async def test_isolation_and_ring(tmp_path: Path) -> None:
    collector = Collector([Broken(), Slow(), MemoryProvider(tmp_path)], capacity=2)
    for _ in range(3):
        snapshot = await collector.sample()
        assert snapshot.metrics["broken"] is None
        assert snapshot.metrics["slow"] is None
        assert snapshot.metrics["memory"] is not None
        assert snapshot.timestamp.tzinfo is not None
    assert len(collector.history) == 2


def test_invalid_collector() -> None:
    with pytest.raises(ValueError):
        Collector([], 0)
    with pytest.raises(ValueError):
        Collector([Broken(), Broken()])


async def test_cancellation_propagates() -> None:
    task = asyncio.create_task(collect_one(Slow()))
    await asyncio.sleep(0)
    task.cancel()
    with pytest.raises(asyncio.CancelledError):
        await task


async def test_memory_free_and_loadavg(tmp_path: Path) -> None:
    (tmp_path / "meminfo").write_text("MemTotal: 100 kB\nMemFree: 20 kB\nMemAvailable: 40 kB\n")
    assert (await MemoryProvider(tmp_path).collect())["free_bytes"] == 20 * 1024
    (tmp_path / "uptime").write_text("123 456")
    (tmp_path / "loadavg").write_text("0.1 0.2 0.3 1/12 42")
    assert await UptimeProvider(tmp_path).collect() == {
        "seconds": 123,
        "load_1m": 0.1,
        "load_5m": 0.2,
        "load_15m": 0.3,
    }
