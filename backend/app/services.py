"""Supervision read-only ; aucune action runit exposée par ce module."""

from datetime import UTC, datetime

from fastapi import APIRouter, Query
from pydantic import BaseModel, ConfigDict
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.auth import CurrentUser
from app.core.config import settings
from app.core.database import ServiceEvent, Session
from app.power import policy
from app.providers.collector import Snapshot

router = APIRouter(prefix="/api/v1/services", tags=["services"])


class EventView(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    ts: datetime
    name: str
    state: str
    previous_state: str | None


async def track_services(db: AsyncSession, samples: list[Snapshot]) -> None:
    """Persiste seulement les transitions connues ; None ne signifie jamais down."""
    last: dict[str, ServiceEvent | None] = {}
    for sample in sorted(samples, key=lambda s: s.timestamp):
        for name in settings.supervised_services:
            value = (sample.metrics.get("services") or {}).get(name)
            if value not in ("up", "down"):
                continue
            if name not in last:
                last[name] = await db.scalar(
                    select(ServiceEvent)
                    .where(ServiceEvent.name == name)
                    .order_by(ServiceEvent.ts.desc(), ServiceEvent.id.desc())
                    .limit(1)
                )
            before = last[name]
            if before and (
                sample.timestamp <= before.ts.replace(tzinfo=UTC) or value == before.state
            ):
                continue
            event = ServiceEvent(
                ts=sample.timestamp,
                name=name,
                state=str(value),
                previous_state=before.state if before else None,
            )
            db.add(event)
            last[name] = event


@router.get("")
async def list_services(user: CurrentUser) -> dict[str, object]:
    # Import différé pour éviter le cycle avec le collecteur.
    from app.monitoring import collector

    sample = collector.history[-1] if collector.history else None
    metrics = sample.metrics.get("services") or {} if sample else {}
    return {
        "timestamp": sample.timestamp.isoformat() if sample else None,
        "stale": not sample
        or (datetime.now(UTC) - sample.timestamp).total_seconds() > max(15, policy.interval_s * 3),
        "items": [
            {
                "name": name,
                "manageable": settings.service_actions_enabled
                and name in settings.managed_services,
                "state": metrics.get(name),
                "pid": metrics.get(f"{name}.pid"),
                "uptime_s": metrics.get(f"{name}.uptime_s"),
            }
            for name in settings.supervised_services
        ],
    }


@router.get("/events", response_model=list[EventView])
async def events(user: CurrentUser, before: int | None = Query(None, gt=0)) -> list[EventView]:
    async with Session() as db:
        query = select(ServiceEvent).order_by(ServiceEvent.id.desc()).limit(100)
        if before is not None:
            query = query.where(ServiceEvent.id < before)
        rows = await db.scalars(query)
        return [EventView.model_validate(row) for row in rows]
