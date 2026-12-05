"""Sondes explicitement configurées, bornées ; aucun scan ni mutation."""

import asyncio
from datetime import UTC, datetime

import httpx
from fastapi import APIRouter

from app.check_config import Check
from app.core.auth import CurrentUser
from app.core.config import settings
from app.providers.android import parse_service, run_command
from app.providers.base import MetricsDict

router = APIRouter(prefix="/api/v1/health-checks", tags=["health-checks"])


async def probe(check: Check) -> int | None:
    """1 sain, 0 réponse négative/connexion refusée, None inaccessible/erreur/timeout."""
    try:
        async with asyncio.timeout(1):
            if check.kind == "service.status":
                if check.service not in settings.supervised_services:
                    return None
                state, _, _ = parse_service(await run_command("sv", "status", check.service))
                return 1 if state == "up" else 0 if state == "down" else None
            if check.kind == "tcp":
                _, writer = await asyncio.open_connection(check.host, check.port)
                try:
                    return 1
                finally:
                    writer.close()
                    await writer.wait_closed()
            host = f"[{check.host}]" if ":" in check.host else check.host
            async with (
                httpx.AsyncClient(trust_env=False, follow_redirects=False, timeout=0.8) as client,
                client.stream("GET", f"http://{host}:{check.port}{check.path}") as response,
            ):
                return int(response.status_code == check.expected_status)
    except ConnectionRefusedError:
        return 0
    except (OSError, TimeoutError, httpx.HTTPError, ValueError):
        return None


class HealthChecksProvider:
    name = "custom_health"
    timeout_s = 5.0

    def available(self) -> bool:
        return settings.health_checks_enabled

    async def collect(self) -> MetricsDict:
        if not settings.health_checks_enabled:
            return {check.name: None for check in settings.health_checks}
        gate = asyncio.Semaphore(2)

        async def one(check: Check) -> tuple[str, int | None]:
            async with gate:
                return check.name, await probe(check)

        return dict(await asyncio.gather(*(one(c) for c in settings.health_checks)))


@router.get("")
async def listing(user: CurrentUser) -> dict[str, object]:
    from app.monitoring import collector

    sample = collector.history[-1] if collector.history else None
    fresh = bool(sample and 0 <= (datetime.now(UTC) - sample.timestamp).total_seconds() <= 180)
    # Pas de cible/IP/chemin retourné ; lecture seule, ne déclenche aucune sonde.
    return {
        "enabled": settings.health_checks_enabled,
        "stale": not fresh,
        "timestamp": sample.timestamp if sample else None,
        "items": [
            {
                "name": c.name,
                "kind": c.kind,
                "healthy": (sample.metrics.get("custom_health") or {}).get(c.name)
                if sample and fresh and settings.health_checks_enabled
                else None,
            }
            for c in settings.health_checks
        ],
    }
