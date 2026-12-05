"""Inventaire passif borné, sans adresse/ligne de commande ni élévation de droits."""

import asyncio
import os
import re
import time
from datetime import UTC, datetime
from pathlib import Path
from typing import Annotated

from fastapi import APIRouter, Depends

from app.core.config import settings
from app.core.database import User
from app.power import policy
from app.service_actions import operator

router = APIRouter(prefix="/api/v1/services", tags=["service-ports"])
SOCKET = re.compile(r"socket:\[([0-9]{1,20})\]")


def inventory(root: Path, pids: dict[str, int]) -> dict[str, object]:
    deadline = time.monotonic() + 1
    complete = True
    readable = 0
    entries: list[dict[str, object]] = []
    owners: dict[str, list[str]] = {}
    unresolved: list[str] = []
    # PID provenant uniquement du dernier échantillon supervisé, jamais de l'API.
    for name, pid in list(pids.items())[:8]:
        try:
            process = root / str(pid)
            before = (process / "stat").read_bytes()[:4096]
            inodes = []
            with os.scandir(process / "fd") as descriptors:
                for index, fd in enumerate(descriptors):
                    if index >= 256 or time.monotonic() > deadline:
                        raise ValueError("Limite")
                    match = SOCKET.fullmatch(os.readlink(fd.path))
                    if match:
                        inodes.append(match[1])
            after = (process / "stat").read_bytes()[:4096]
            # starttime (champ 22) stable, nom de processus pouvant contenir espaces/parenthèses.
            if before.rsplit(b")", 1)[1].split()[19] != after.rsplit(b")", 1)[1].split()[19]:
                raise ValueError("PID réutilisé")
            for inode in inodes:
                owners.setdefault(inode, []).append(name)
        except (OSError, ValueError, IndexError):
            complete = False
            unresolved.append(name)
    for table in ("tcp", "tcp6", "udp", "udp6"):
        try:
            with (root / "net" / table).open("rb") as handle:
                data = handle.read(262145)
            if len(data) > 262144 or time.monotonic() > deadline:
                raise ValueError("Limite")
            readable += 1
            for line in data.splitlines()[1:]:
                if len(entries) >= 512 or time.monotonic() > deadline:
                    complete = False
                    break
                fields = line.split()
                if len(fields) < 10:
                    complete = False
                    continue
                if fields[3] != (b"0A" if table.startswith("tcp") else b"07"):
                    continue
                try:
                    address, raw_port = fields[1].split(b":")
                    if len(address) != (32 if table.endswith("6") else 8):
                        raise ValueError("Adresse")
                    int(address, 16)
                    port = int(raw_port, 16)
                    inode = fields[9].decode("ascii")
                    if not 1 <= port <= 65535 or not inode.isdigit():
                        raise ValueError("Socket")
                except (ValueError, UnicodeError):
                    complete = False
                    continue
                entries.append(
                    {
                        "protocol": "tcp" if table.startswith("tcp") else "udp",
                        "family": "ipv6" if table.endswith("6") else "ipv4",
                        "port": port,
                        "binding": "wildcard" if int(address, 16) == 0 else "specific",
                        "services": sorted(set(owners.get(inode, []))),
                    }
                )
        except (OSError, ValueError):
            complete = False
    return {
        "status": "ok" if complete else "partial" if readable else "unavailable",
        "items": entries,
        "unresolved_services": unresolved,
    }


lock = asyncio.Lock()
cache: dict[str, object] | None = None
cached_at = 0.0
cache_key: tuple[tuple[tuple[str, int], ...], bool] | None = None


@router.get("/ports")
async def ports(user: Annotated[User, Depends(operator)]) -> dict[str, object]:
    from app.monitoring import collector

    global cache, cached_at, cache_key
    sample = collector.history[-1] if collector.history else None
    fresh = bool(
        sample
        and 0
        <= (datetime.now(UTC) - sample.timestamp).total_seconds()
        <= max(15, policy.interval_s * 3)
    )
    metrics = (sample.metrics.get("services") or {}) if sample and fresh else {}
    pids = {}
    for name in settings.supervised_services[:8]:
        pid = metrics.get(f"{name}.pid")
        if metrics.get(name) == "up" and type(pid) is int and 0 < pid <= 4194304:
            pids[name] = pid
    key = (tuple(sorted(pids.items())), fresh)
    async with lock:
        if cache is None or cache_key != key or time.monotonic() - cached_at >= 10:
            cache = await asyncio.to_thread(inventory, Path("/proc"), pids)
            cache = {
                **cache,
                "timestamp": datetime.now(UTC).isoformat(),
                "service_sample_stale": not fresh,
            }
            cache_key, cached_at = key, time.monotonic()
        return cache
