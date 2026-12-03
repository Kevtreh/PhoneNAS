"""Collecte périodique et API de monitoring, toujours derrière authentification."""

import asyncio
import csv
import io
import json
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager, suppress
from datetime import UTC, datetime, timedelta

import httpx
from fastapi import APIRouter, FastAPI, HTTPException, Query
from fastapi.responses import Response, StreamingResponse
from sqlalchemy import delete, select

from app.alerts import TemperatureAlert
from app.core.auth import CurrentUser
from app.core.config import settings
from app.core.database import Metric, Session
from app.providers.android import BatteryProvider, ServiceProvider, ThermalProvider
from app.providers.collector import Collector, Snapshot
from app.providers.system import CpuProvider, MemoryProvider, StorageProvider, UptimeProvider

collector = Collector(
    [
        CpuProvider(),
        MemoryProvider(),
        StorageProvider(),
        UptimeProvider(),
        BatteryProvider(),
        ThermalProvider(),
        ServiceProvider(settings.supervised_services),
    ]
)
temperature_alert = TemperatureAlert(settings.temperature_threshold)
alert_status = "unconfigured"
router = APIRouter(prefix="/api/v1/system", tags=["monitoring"])


async def flush(samples: list[Snapshot]) -> None:
    async with Session() as db:
        db.add_all([Metric(ts=s.timestamp, payload=s.model_dump(mode="json")) for s in samples])
        await db.execute(delete(Metric).where(Metric.ts < datetime.now(UTC) - timedelta(hours=24)))
        await db.commit()


async def run() -> None:
    global alert_status
    pending: list[Snapshot] = []
    try:
        while True:
            sample = await collector.sample()
            pending.append(sample)
            value = (sample.metrics.get("thermal") or {}).get("max_celsius")
            async with httpx.AsyncClient(follow_redirects=False, trust_env=False) as client:
                alert_status = await temperature_alert.evaluate(
                    float(value) if isinstance(value, (int, float)) else None,
                    settings.telegram_bot_token,
                    settings.telegram_chat_id,
                    client,
                )
            if len(pending) >= 6:
                try:
                    await flush(pending)
                except Exception:
                    # Tampon borné en cas de base indisponible ; pas de logs de données brutes.
                    pending = pending[-720:]
                else:
                    pending.clear()
            await asyncio.sleep(5)
    finally:
        if pending:
            await flush(pending)


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    task = asyncio.create_task(run())
    try:
        yield
    finally:
        task.cancel()
        with suppress(asyncio.CancelledError):
            await task


@router.get("/overview", response_model=Snapshot)
async def overview(user: CurrentUser) -> Snapshot:
    if not collector.history:
        raise HTTPException(503, "Collecte en cours")
    return collector.history[-1]


@router.get("/metrics")
async def metrics(
    user: CurrentUser, hours: int = Query(24, ge=1, le=24)
) -> list[dict[str, object]]:
    async with Session() as db:
        rows = await db.scalars(
            select(Metric)
            .where(Metric.ts >= datetime.now(UTC) - timedelta(hours=hours))
            .order_by(Metric.ts)
            .limit(17280)
        )
        return [row.payload for row in rows]


@router.get("/export.csv")
async def export(user: CurrentUser, hours: int = Query(24, ge=1, le=24)) -> Response:
    rows = await metrics(user, hours)
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(["timestamp", "provider", "metric", "value"])
    for row in rows:
        payload = Snapshot.model_validate(row)
        for provider, values in payload.metrics.items():
            for key, value in (values or {}).items():
                # Noms de métriques internes uniquement, jamais d'entrée utilisateur en cellule.
                writer.writerow(
                    [
                        payload.timestamp.isoformat(),
                        provider,
                        key,
                        value if isinstance(value, (int, float)) else "",
                    ]
                )
    return Response(
        output.getvalue(),
        media_type="text/csv",
        headers={"Content-Disposition": 'attachment; filename="metrics.csv"'},
    )


@router.get("/stream")
async def stream(user: CurrentUser) -> StreamingResponse:
    async def events() -> AsyncIterator[str]:
        # Flux court : le client doit se réauthentifier à chaque reconnexion.
        for _ in range(6):
            if collector.history:
                yield "data: " + json.dumps(collector.history[-1].model_dump(mode="json")) + "\n\n"
            else:
                yield ": waiting\n\n"
            await asyncio.sleep(5)

    return StreamingResponse(
        events(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-store", "X-Accel-Buffering": "no"},
    )


@router.get("/alert-status")
async def alert_state(user: CurrentUser) -> dict[str, str]:
    return {"temperature": alert_status}
