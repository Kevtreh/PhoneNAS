"""Lecteurs Linux/Termux sans commande shell ni dépendance native supplémentaire."""

import asyncio
import os
from pathlib import Path

from app.providers.base import MetricsDict


def read_text(path: Path) -> str | None:
    """Une permission Android refusée est une absence de mesure, pas un zéro."""
    try:
        return path.read_text(encoding="ascii")
    except (OSError, UnicodeError):
        return None


class MemoryProvider:
    name = "memory"
    timeout_s = 1.0

    def __init__(self, proc: Path = Path("/proc")) -> None:
        self.proc = proc

    def available(self) -> bool:
        return read_text(self.proc / "meminfo") is not None

    async def collect(self) -> MetricsDict:
        text = await asyncio.to_thread(read_text, self.proc / "meminfo")
        values: dict[str, int] = {}
        for line in (text or "").splitlines():
            parts = line.split()
            if len(parts) >= 2 and parts[1].isdigit():
                values[parts[0].rstrip(":")] = int(parts[1]) * 1024
        total, available = values.get("MemTotal"), values.get("MemAvailable")
        return {
            "total_bytes": total,
            "available_bytes": available,
            "free_bytes": values.get("MemFree"),
            "used_bytes": total - available
            if total is not None and available is not None
            else None,
            "cached_bytes": values.get("Cached"),
            "swap_total_bytes": values.get("SwapTotal"),
            "swap_free_bytes": values.get("SwapFree"),
        }


class CpuProvider:
    name = "cpu"
    timeout_s = 1.0

    def __init__(self, proc: Path = Path("/proc")) -> None:
        self.proc = proc
        self.previous: dict[str, tuple[int, int]] = {}

    def available(self) -> bool:
        return read_text(self.proc / "stat") is not None

    async def collect(self) -> MetricsDict:
        text = await asyncio.to_thread(read_text, self.proc / "stat")
        result: MetricsDict = {"usage_percent": None}
        current: dict[str, tuple[int, int]] = {}
        for line in (text or "").splitlines():
            parts = line.split()
            if not parts or not parts[0].startswith("cpu"):
                continue
            if len(parts) < 5 or not all(x.isdigit() for x in parts[1:]):
                continue
            # guest et guest_nice sont déjà comptés dans user/nice.
            ticks = [int(x) for x in parts[1:9]]
            total, idle = sum(ticks), ticks[3] + (ticks[4] if len(ticks) > 4 else 0)
            name = parts[0]
            current[name] = total, idle
            previous = self.previous.get(name)
            usage = None
            if previous and total > previous[0] and idle >= previous[1]:
                usage = max(
                    0.0, min(100.0, 100 * (1 - (idle - previous[1]) / (total - previous[0])))
                )
            result["usage_percent" if name == "cpu" else f"{name}_percent"] = usage
        self.previous = current
        return result


class StorageProvider:
    name = "storage"
    timeout_s = 1.0

    def __init__(self, path: Path | None = None, name: str = "storage") -> None:
        self.name = name
        self.path = path if path is not None else Path.home()

    def available(self) -> bool:
        return self.path.is_dir()

    async def collect(self) -> MetricsDict:
        try:
            stat = await asyncio.to_thread(os.statvfs, self.path)
        except OSError:
            return {"total_bytes": None, "free_bytes": None, "used_percent": None}
        total = stat.f_blocks * stat.f_frsize
        return {
            "total_bytes": total,
            "free_bytes": stat.f_bavail * stat.f_frsize,
            "used_percent": 100 * (1 - stat.f_bfree / stat.f_blocks) if total else None,
        }


class UptimeProvider:
    name = "uptime"
    timeout_s = 1.0

    def __init__(self, proc: Path = Path("/proc")) -> None:
        self.proc = proc

    def available(self) -> bool:
        return read_text(self.proc / "uptime") is not None

    async def collect(self) -> MetricsDict:
        text = await asyncio.to_thread(read_text, self.proc / "uptime")
        try:
            seconds = float((text or "").split()[0])
        except (ValueError, IndexError):
            seconds = None
        load = await asyncio.to_thread(read_text, self.proc / "loadavg")
        values: MetricsDict = {
            "seconds": seconds,
            "load_1m": None,
            "load_5m": None,
            "load_15m": None,
        }
        try:
            for key, value in zip(
                ("load_1m", "load_5m", "load_15m"), (load or "").split()[:3], strict=True
            ):
                values[key] = float(value)
        except ValueError:
            pass
        return values
