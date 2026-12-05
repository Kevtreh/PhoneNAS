"""Diagnostic processus local, borné, sans nom libre ni commande d'arrêt."""

import asyncio
import os
import time
from pathlib import Path
from typing import Annotated, TypedDict

from fastapi import APIRouter, Depends

from app.core.database import User
from app.service_actions import operator

router = APIRouter(prefix="/api/v1/system/process-advice", tags=["process-advice"])


def scan(root: Path) -> tuple[dict[int, tuple[int, int, int]], bool]:
    result: dict[int, tuple[int, int, int]] = {}
    complete = True
    deadline = time.monotonic() + 0.3
    try:
        with os.scandir(root) as entries:
            for index, entry in enumerate(entries):
                if index >= 4096 or len(result) >= 512 or time.monotonic() > deadline:
                    complete = False
                    break
                if not entry.name.isdecimal():
                    continue
                try:
                    if entry.stat(follow_symlinks=False).st_uid != os.getuid():
                        continue
                    with (Path(entry.path) / "stat").open("rb") as handle:
                        raw = handle.read(4097)
                    if len(raw) > 4096:
                        raise ValueError("Limite")
                    fields = raw.rsplit(b")", 1)[1].split()
                    ticks = int(fields[11]) + int(fields[12])
                    start, rss = int(fields[19]), int(fields[21])
                    if min(ticks, start, rss) < 0:
                        raise ValueError("Compteurs")
                    result[int(entry.name)] = (start, ticks, rss * os.sysconf("SC_PAGE_SIZE"))
                except (OSError, ValueError, IndexError):
                    complete = False
    except OSError:
        complete = False
    return result, complete


class ProcessRow(TypedDict):
    pid: int
    cpu_percent_one_core: float | None
    rss_bytes: int
    suggestion: str


def rank(
    before: dict[int, tuple[int, int, int]],
    after: dict[int, tuple[int, int, int]],
    elapsed: float,
    hz: int,
) -> list[ProcessRow]:
    rows: list[ProcessRow] = []
    for pid, (start, ticks, memory) in after.items():
        old = before.get(pid)
        cpu = (
            100 * (ticks - old[1]) / hz / elapsed
            if old and old[0] == start and ticks >= old[1] and elapsed > 0 and hz > 0
            else None
        )
        rows.append(
            {
                "pid": pid,
                "cpu_percent_one_core": round(cpu, 1) if cpu is not None else None,
                "rss_bytes": memory,
                "suggestion": "Inspecter le PID ; envisager Éco. Aucun arrêt automatique."
                if (cpu is not None and cpu >= 50) or memory >= 104857600
                else "Aucune action suggérée.",
            }
        )
    return sorted(
        rows,
        key=lambda row: (float(row["cpu_percent_one_core"] or 0), int(row["rss_bytes"])),
        reverse=True,
    )[:20]


lock = asyncio.Lock()
cache: dict[str, object] | None = None
cached_at = 0.0


async def collect() -> dict[str, object]:
    def capture() -> tuple[dict[int, tuple[int, int, int]], bool, float]:
        data, complete = scan(Path("/proc"))
        return data, complete, time.monotonic()

    before, first, start = await asyncio.to_thread(capture)
    await asyncio.sleep(0.1)
    after, second, end = await asyncio.to_thread(capture)
    return {
        "status": "ok" if first and second else "partial" if after else "unavailable",
        "items": rank(before, after, end - start, os.sysconf("SC_CLK_TCK")),
        "sample_window_s": round(end - start, 3),
    }


@router.get("")
async def advice(user: Annotated[User, Depends(operator)]) -> dict[str, object]:
    global cache, cached_at
    async with lock:
        if cache is None or time.monotonic() - cached_at >= 10:
            cache = await collect()
            cached_at = time.monotonic()
        return cache
