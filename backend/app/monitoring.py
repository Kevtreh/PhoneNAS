"""Collecte périodique et API de monitoring, toujours derrière authentification."""

import asyncio
import csv
import io
import json
import time
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager, suppress
from datetime import UTC, datetime
from pathlib import Path

from fastapi import APIRouter, FastAPI, HTTPException, Query
from fastapi.responses import Response, StreamingResponse

from app import maintenance_mode, managed_logs, notifications
from app.alert_rules import evaluate_batch
from app.alert_rules import lock as rules_lock
from app.core.auth import CurrentUser
from app.core.config import settings
from app.core.database import Metric, Session
from app.custom_checks import HealthChecksProvider
from app.health_score import score
from app.metric_store import history, write_samples
from app.power import load_policy, policy
from app.providers.android import BatteryProvider, ServiceProvider, ThermalProvider
from app.providers.collector import Collector, Snapshot
from app.providers.network import ConnectivityProvider, CpuFrequencyProvider, NetworkProvider
from app.providers.system import CpuProvider, MemoryProvider, StorageProvider, UptimeProvider
from app.scheduler import loop as scheduler_loop
from app.services import track_services

collector = Collector(
    [
        HealthChecksProvider(),
        CpuProvider(),
        CpuFrequencyProvider(),
        NetworkProvider(),
        ConnectivityProvider(settings.latency_host, settings.latency_port),
        MemoryProvider(),
        StorageProvider(),
        *(
            StorageProvider(Path(path), f"storage_{i}")
            for i, path in enumerate(settings.storage_paths)
        ),
        UptimeProvider(),
        BatteryProvider(),
        ThermalProvider(),
        ServiceProvider(settings.supervised_services),
    ],
    workers=lambda: policy.workers,
)
router = APIRouter(prefix="/api/v1/system", tags=["monitoring"])


async def flush(samples: list[Snapshot]) -> None:
    async with rules_lock, Session() as db:
        db.add_all([Metric(ts=s.timestamp, payload=s.model_dump(mode="json")) for s in samples])
        await write_samples(db, samples, datetime.now(UTC))
        await track_services(db, samples)
        await evaluate_batch(db, samples, datetime.now(UTC))
        await db.commit()


async def run() -> None:
    pending: list[Snapshot] = []
    last_write = time.monotonic()
    try:
        while True:
            sample = await collector.sample()
            sample.metrics["health_score"] = score(sample.metrics)
            pending.append(sample)
            if len(pending) >= 6 or time.monotonic() - last_write >= 30:
                try:
                    await flush(pending)
                except Exception:
                    # Tampon borné en cas de base indisponible ; pas de logs de données brutes.
                    pending = pending[-720:]
                else:
                    pending.clear()
                    last_write = time.monotonic()
            await asyncio.sleep(policy.interval_s)
    finally:
        if pending:
            await flush(pending)


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    from app.nas_backups import recover as recover_backups

    await recover_backups()
    await maintenance_mode.load()
    await load_policy()
    managed_logs.start()
    task = asyncio.create_task(run(), name="phonenas-collector")
    scheduled = asyncio.create_task(scheduler_loop(), name="phonenas-scheduler")
    notifier = asyncio.create_task(notifications.loop(), name="phonenas-notifications")
    try:
        yield
    finally:
        task.cancel()
        scheduled.cancel()
        notifier.cancel()
        try:
            with suppress(asyncio.CancelledError):
                await task
        finally:
            try:
                with suppress(asyncio.CancelledError):
                    await scheduled
            finally:
                with suppress(asyncio.CancelledError):
                    try:
                        await notifier
                    finally:
                        managed_logs.stop()


@router.get("/overview", response_model=Snapshot)
async def overview(user: CurrentUser) -> Snapshot:
    if not collector.history:
        raise HTTPException(503, "Collecte en cours")
    return collector.history[-1]


@router.get("/metrics")
async def metrics(
    user: CurrentUser, hours: int = Query(24, ge=1, le=720)
) -> list[dict[str, object]]:
    async with Session() as db:
        return await history(db, hours, datetime.now(UTC))


@router.get("/export.csv")
async def export(user: CurrentUser, hours: int = Query(24, ge=1, le=720)) -> Response:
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
            await asyncio.sleep(policy.interval_s)

    return StreamingResponse(
        events(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-store", "X-Accel-Buffering": "no"},
    )


@router.get("/alert-status")
async def alert_state(user: CurrentUser) -> dict[str, str]:
    return {"temperature": "use_alert_rules", "notifications": notifications.worker_status}


@router.get("/battery")
async def battery(user: CurrentUser) -> dict[str, object]:
    sample = await overview(user)
    return {"timestamp": sample.timestamp, "metrics": sample.metrics.get("battery")}


@router.get("/storage")
async def storage(user: CurrentUser) -> dict[str, object]:
    sample = await overview(user)
    return {
        "timestamp": sample.timestamp,
        "metrics": {
            k: v for k, v in sample.metrics.items() if k == "storage" or k.startswith("storage_")
        },
    }


@router.get("/network")
async def network(user: CurrentUser) -> dict[str, object]:
    sample = await overview(user)
    return {
        "timestamp": sample.timestamp,
        "metrics": {k: sample.metrics.get(k) for k in ("network", "connectivity")},
    }


@router.get("/health-score")
async def health_score(user: CurrentUser) -> dict[str, object]:
    sample = await overview(user)
    return {"timestamp": sample.timestamp, "metrics": score(sample.metrics)}
