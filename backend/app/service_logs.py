"""Tail borné de logs structurés autorisés ; aucun message brut/secret réémis."""

import asyncio
import json
import os
import stat
from collections.abc import AsyncIterator
from datetime import datetime
from pathlib import Path

from fastapi import APIRouter, HTTPException, Query
from fastapi.responses import StreamingResponse

from app.cleanup import directory_fd
from app.core.auth import CurrentUser
from app.core.config import settings
from app.log_parsers import parse

router = APIRouter(prefix="/api/v1/service-logs", tags=["logs"])
ACTIONS = {
    "app.event",
    "login",
    "logout",
    "bootstrap",
    "users.create",
    "users.update",
    "services.start",
    "services.stop",
    "services.restart",
    "cleanup.execute",
    "collector.persist",
    "scheduler.run",
}
STATUSES = {"ok", "failed", "denied", "requested", "cancelled", "partial", "degraded"}


def tail(path: str, query: str, format_name: str = "safe-json") -> list[dict[str, str]]:
    target = Path(path)
    parent = directory_fd(str(target.parent))
    fd = None
    try:
        fd = os.open(target.name, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK, dir_fd=parent)
        info = os.fstat(fd)
        if not stat.S_ISREG(info.st_mode) or info.st_nlink != 1 or info.st_uid != os.getuid():
            raise ValueError("Source non autorisée")
        start = max(0, info.st_size - 65536)
        os.lseek(fd, start, os.SEEK_SET)
        data = os.read(fd, 65536)
        lines = data.splitlines()
        if start:
            lines = lines[1:]
        result = []
        for line in lines:
            if len(line) > 8192:
                continue
            if format_name != "safe-json":
                event = parse(line, format_name)
                if event and (not query or query.casefold() in " ".join(event.values()).casefold()):
                    result.append(event)
                continue
            try:
                entry = json.loads(line)
                if not isinstance(entry, dict):
                    continue
                action, status, level, ts = (
                    entry.get(k) for k in ("action", "status", "level", "ts")
                )
                if (
                    not isinstance(action, str)
                    or action not in ACTIONS
                    or not isinstance(status, str)
                    or status not in STATUSES
                    or not isinstance(level, str)
                    or level not in {"DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"}
                    or not isinstance(ts, str)
                    or len(ts) > 40
                ):
                    continue
                timestamp = datetime.fromisoformat(ts).isoformat()
                safe = {"ts": timestamp, "level": level, "action": action, "status": status}
                if not query or query in f"{action} {status} {level}":
                    result.append(safe)
            except (ValueError, UnicodeError, TypeError):
                continue
        return result[-200:]
    finally:
        if fd is not None:
            os.close(fd)
        os.close(parent)


def read_source(name: str, query: str) -> list[dict[str, str]]:
    path = settings.service_log_paths.get(name)
    if path is None:
        raise HTTPException(404, "Source non autorisée")
    try:
        return tail(path, query, settings.service_log_formats.get(name, "safe-json"))
    except (OSError, ValueError):
        raise HTTPException(409, "Source indisponible") from None


@router.get("")
async def sources(user: CurrentUser) -> dict[str, list[str]]:
    return {"items": sorted(settings.service_log_paths)}


@router.get("/{name}")
async def logs(
    name: str, user: CurrentUser, q: str = Query("", max_length=64)
) -> dict[str, object]:
    return {
        "items": await asyncio.to_thread(read_source, name, q),
        "format": settings.service_log_formats.get(name, "safe-json"),
    }


@router.get("/{name}/stream")
async def stream(
    name: str, user: CurrentUser, q: str = Query("", max_length=64)
) -> StreamingResponse:
    if name not in settings.service_log_paths:
        raise HTTPException(404, "Source non autorisée")

    async def events() -> AsyncIterator[str]:
        for _ in range(6):
            try:
                payload = {"status": "ok", "items": await asyncio.to_thread(read_source, name, q)}
            except HTTPException:
                payload = {"status": "unavailable", "items": []}
            yield "data: " + json.dumps(payload) + "\n\n"
            await asyncio.sleep(2)

    return StreamingResponse(
        events(), media_type="text/event-stream", headers={"Cache-Control": "no-store"}
    )
