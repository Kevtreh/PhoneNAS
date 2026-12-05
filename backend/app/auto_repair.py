"""Réparation opt-in d'un service tombé ; budget durable partagé avec l'opérateur."""

import asyncio
from datetime import UTC, datetime, timedelta
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Path, Request
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import func, select

from app import maintenance_mode
from app.alert_rules import utc
from app.core.auth import CurrentUser, require_admin
from app.core.config import settings
from app.core.database import Audit, PowerProfile, RepairPolicy, Session, User
from app.power import policy as power_policy
from app.providers.android import ServiceProvider
from app.providers.collector import Snapshot
from app.service_actions import actions

router = APIRouter(prefix="/api/v1/auto-repair", tags=["auto-repair"])
Admin = Annotated[User, Depends(require_admin)]
lock = asyncio.Lock()


class PolicyBody(BaseModel):
    model_config = ConfigDict(extra="forbid")
    enabled: bool = False
    down_duration_s: int = Field(default=30, ge=10, le=3600)


class DeletePolicy(BaseModel):
    model_config = ConfigDict(extra="forbid")
    version: int = Field(ge=1)
    confirm: bool


class PolicyView(PolicyBody):
    model_config = ConfigDict(extra="forbid", from_attributes=True)
    service: str
    version: int
    observed_state: str
    last_result: str | None
    last_attempt_at: datetime | None


@router.get("")
async def policies(user: CurrentUser) -> dict[str, object]:
    async with Session() as db:
        rows = await db.scalars(select(RepairPolicy).order_by(RepairPolicy.service).limit(8))
        return {
            "enabled": settings.auto_repair_enabled,
            "actions_enabled": settings.service_actions_enabled,
            "catalog": sorted(set(settings.managed_services) & set(settings.supervised_services)),
            "items": [PolicyView.model_validate(row) for row in rows],
        }


@router.put("/{service}", response_model=PolicyView)
async def save(
    service: Annotated[str, Path(pattern=r"^[A-Za-z0-9][A-Za-z0-9-]{0,63}$")],
    body: PolicyBody,
    user: Admin,
    request: Request,
) -> PolicyView:
    async with lock, Session() as db:
        actor = await db.get(User, user.id)
        if not actor or not actor.is_active or actor.role != "admin":
            raise HTTPException(403, "Droits administrateur requis")
        row = await db.get(RepairPolicy, service)
        # Toujours permettre de désactiver une ancienne politique hors catalogue.
        if body.enabled or row is None:
            if (
                service not in settings.managed_services
                or service not in settings.supervised_services
            ):
                raise HTTPException(422, "Service non autorisé/supervisé")
            ServiceProvider(settings.managed_services)
            ServiceProvider(settings.supervised_services)
        if row is None:
            count = await db.scalar(select(func.count()).select_from(RepairPolicy))
            if count is not None and count >= 8:
                raise HTTPException(409, "Maximum huit politiques")
            row = RepairPolicy(service=service, version=0)
            db.add(row)
        row.enabled, row.down_duration_s = body.enabled, body.down_duration_s
        row.owner_id, row.version = actor.id, row.version + 1
        row.activated_at = datetime.now(UTC)
        row.pending_since = row.last_sample_at = None
        row.observed_state = "unknown"
        row.last_result = None
        db.add(
            Audit(
                user_id=actor.id,
                action="repair.policy.save",
                target=f"service:{service}",
                status="ok",
                ip=request.client.host if request.client else None,
            )
        )
        await db.commit()
        return PolicyView.model_validate(row)


@router.delete("/{service}")
async def remove(service: str, body: DeletePolicy, user: Admin, request: Request) -> dict[str, str]:
    if not body.confirm:
        raise HTTPException(422, "Confirmation explicite requise")
    async with lock, Session() as db:
        actor = await db.get(User, user.id)
        if not actor or not actor.is_active or actor.role != "admin":
            raise HTTPException(403, "Droits administrateur requis")
        row = await db.get(RepairPolicy, service)
        if row is None:
            raise HTTPException(404, "Politique absente")
        if row.enabled or row.version != body.version:
            raise HTTPException(409, "Désactiver puis actualiser avant suppression")
        await db.delete(row)
        db.add(
            Audit(
                user_id=actor.id,
                action="repair.policy.delete",
                target=f"service:{service}",
                status="ok",
                ip=request.client.host if request.client else None,
            )
        )
        await db.commit()
    return {"status": "ok"}


async def finish(service: str, result: str, owner_id: int) -> None:
    async with Session() as db:
        row = await db.get(RepairPolicy, service)
        if row:
            row.last_result = result
            if result in {"ok", "state_changed", "denied", "unknown", "maintenance"}:
                row.pending_since = None
                row.observed_state = "recovering" if result == "ok" else "unknown"
        db.add(
            Audit(
                user_id=owner_id,
                action="repair.attempt",
                target=f"service:{service}",
                status=result,
            )
        )
        await db.commit()


async def evaluate(sample: Snapshot, now: datetime) -> None:
    if (
        maintenance_mode.state.enabled
        or not bool(settings.auto_repair_enabled)
        or not bool(settings.service_actions_enabled)
        or lock.locked()
    ):
        return
    at = utc(sample.timestamp)
    if not 0 <= (now - at).total_seconds() <= max(30, 3 * power_policy.interval_s):
        return
    async with lock:
        async with Session() as db:
            names = list(
                await db.scalars(
                    select(RepairPolicy.service).where(RepairPolicy.enabled.is_(True)).limit(8)
                )
            )
        for service in names:
            if not settings.auto_repair_enabled or not settings.service_actions_enabled:
                break
            async with Session() as db:
                row = await db.get(RepairPolicy, service)
                if not row or not row.enabled:
                    continue
                owner = await db.get(User, row.owner_id)
                if (
                    not owner
                    or not owner.is_active
                    or owner.role != "admin"
                    or service not in settings.managed_services
                    or service not in settings.supervised_services
                ):
                    row.pending_since = None
                    row.last_result, row.observed_state = "denied", "unknown"
                    await db.commit()
                    continue
                if not 10 <= row.down_duration_s <= 3600:
                    row.last_result = "invalid_policy"
                    row.pending_since = None
                    await db.commit()
                    continue
                profiles = list(
                    await db.scalars(
                        select(PowerProfile).where(PowerProfile.is_active.is_(True)).limit(2)
                    )
                )
                if len(profiles) > 1 or any(
                    profile.service_states.get(service) == "down" for profile in profiles
                ):
                    row.pending_since = None
                    row.last_result, row.observed_state = "profile_suppressed", "paused"
                    await db.commit()
                    continue
                if at < utc(row.activated_at) or (
                    row.last_sample_at and at <= utc(row.last_sample_at)
                ):
                    continue
                if row.last_sample_at and (at - utc(row.last_sample_at)).total_seconds() > max(
                    30, 3 * power_policy.interval_s
                ):
                    row.pending_since = None
                state = (sample.metrics.get("services") or {}).get(service)
                row.last_sample_at = at
                if state != "down":
                    row.pending_since = None
                    row.observed_state = "up" if state == "up" else "unknown"
                    await db.commit()
                    continue
                row.observed_state = "down"
                if row.pending_since is None:
                    row.pending_since = at
                if (at - utc(row.pending_since)).total_seconds() < row.down_duration_s:
                    await db.commit()
                    continue
                if (
                    row.last_result == "budget_exhausted"
                    and row.last_attempt_at
                    and now < utc(row.last_attempt_at) + timedelta(seconds=600)
                ):
                    await db.commit()
                    continue
                # Consommer l'échantillon AVANT l'effet ; aucun replay du même sample après crash.
                row.last_result, row.last_attempt_at = "requested", now
                owner_id, version = owner.id, row.version
                db.add(
                    Audit(
                        user_id=owner_id,
                        action="repair.attempt",
                        target=f"service:{service}",
                        status="requested",
                    )
                )
                await db.commit()
            try:
                await actions.execute(
                    service,
                    "restart",
                    owner_id,
                    None,
                    expected_state="down",
                    admin_only=True,
                    repair_version=version,
                )
                result = "ok"
            except HTTPException as exc:
                result = {
                    429: "budget_exhausted",
                    409: "state_changed",
                    403: "denied",
                    423: "maintenance",
                }.get(exc.status_code, "failed")
            except asyncio.CancelledError:
                await asyncio.shield(finish(service, "unknown", owner_id))
                raise
            await finish(service, result, owner_id)


async def tick() -> None:
    if not settings.auto_repair_enabled or not settings.service_actions_enabled:
        return
    from app.monitoring import collector

    if collector.history:
        await evaluate(collector.history[-1], datetime.now(UTC))
