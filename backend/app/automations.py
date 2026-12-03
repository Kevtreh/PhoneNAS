"""Une action fermée par épisode, intention durable et confirmation du cleanup."""

import asyncio
import hashlib
import json
from datetime import UTC, datetime, timedelta
from typing import Annotated, Literal

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, ConfigDict, Field, model_validator
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app import maintenance_mode
from app.alert_rules import lock, quiet, utc
from app.cleanup import ExecuteRequest, PreviewRequest, cleanup
from app.core.auth import require_admin
from app.core.config import settings
from app.core.database import (
    Alert,
    AlertRule,
    Audit,
    Automation,
    AutomationRun,
    MaintenanceState,
    PowerProfile,
    Session,
    User,
)
from app.power import mutate
from app.power import policy as power_policy
from app.providers.android import ServiceProvider, parse_service
from app.service_actions import actions, operator

router = APIRouter(prefix="/api/v1/automations", tags=["automations"])
Admin = Annotated[User, Depends(require_admin)]
Operator = Annotated[User, Depends(operator)]
worker_lock = asyncio.Lock()
Kinds = Literal["service.restart", "cleanup", "power.performance", "power.balanced", "power.eco"]


class Body(BaseModel):
    model_config = ConfigDict(extra="forbid")
    enabled: bool = False
    kind: Kinds
    target: str = Field(default="", max_length=64, pattern=r"^[A-Za-z0-9-]*$")
    min_age_hours: int = Field(default=24, ge=1, le=8760)
    cooldown_s: int = Field(default=900, ge=60, le=86400)

    @model_validator(mode="after")
    def shape(self) -> "Body":
        if self.kind.startswith("power.") == bool(self.target):
            raise ValueError("Cible requise uniquement pour service/nettoyage")
        return self


class View(Body):
    model_config = ConfigDict(from_attributes=True)
    rule_id: int
    version: int


class RunView(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    alert_id: int
    rule_id: int
    kind: str
    target: str
    status: str
    result_code: str | None
    created_at: datetime


async def fingerprint(db: AsyncSession, kind: str, target: str) -> str:
    data: object
    if kind == "service.restart":
        ServiceProvider((target,))
        if target not in settings.managed_services:
            raise ValueError("Service hors liste blanche")
        data = [kind, target]
    elif kind == "cleanup":
        PreviewRequest(root=target)
        path = settings.cleanup_roots.get(target)
        if path is None:
            raise ValueError("Racine inconnue")
        data = [kind, path, settings.cleanup_root_types.get(target, "selective")]
    else:
        if kind not in {"power.performance", "power.balanced", "power.eco"}:
            raise ValueError("Action inconnue")
        row = await db.get(PowerProfile, kind.split(".")[1])
        if not row:
            raise ValueError("Profil absent")
        data = [
            kind,
            row.interval_s,
            row.workers,
            row.pause_heavy,
            row.thermal_limit_c,
            row.service_states,
        ]
    return hashlib.sha256(json.dumps(data, sort_keys=True).encode()).hexdigest()


@router.get("")
async def listing(user: Operator) -> dict[str, object]:
    async with Session() as db:
        return {
            "enabled": settings.automations_enabled,
            "services": list(settings.managed_services),
            "roots": sorted(settings.cleanup_roots),
            "items": [
                View.model_validate(p)
                for p in await db.scalars(select(Automation).order_by(Automation.rule_id).limit(32))
            ],
        }


@router.get("/runs")
async def runs(user: Operator) -> list[RunView]:
    async with Session() as db:
        return [
            RunView.model_validate(p)
            for p in await db.scalars(
                select(AutomationRun).order_by(AutomationRun.id.desc()).limit(100)
            )
        ]


@router.put("/{rule_id}", response_model=View)
async def save(rule_id: int, body: Body, user: Admin, request: Request) -> View:
    async with lock, Session() as db:
        actor = await db.get(User, user.id)
        if not actor or not actor.is_active or actor.role != "admin":
            raise HTTPException(403, "Droits administrateur requis")
        if not await db.get(AlertRule, rule_id):
            raise HTTPException(404, "Règle absente")
        current = await db.get(Automation, rule_id)
        try:
            digest = await fingerprint(db, body.kind, body.target)
        except ValueError:
            if (
                body.enabled
                or not current
                or current.kind != body.kind
                or current.target != body.target
            ):
                raise HTTPException(422, "Cible indisponible") from None
            digest = current.fingerprint
        if current is None:
            current = Automation(rule_id=rule_id, version=0)
            db.add(current)
        for key, value in body.model_dump().items():
            setattr(current, key, value)
        current.version += 1
        current.owner_id, current.fingerprint, current.activated_at = (
            actor.id,
            digest,
            datetime.now(UTC),
        )
        db.add(
            Audit(
                user_id=actor.id,
                action="automations.save",
                target=f"rule:{rule_id}",
                status="ok",
                ip=request.client.host if request.client else None,
            )
        )
        await db.commit()
        return View.model_validate(current)


async def enqueue(db: AsyncSession, rule: AlertRule, alert: Alert, now: datetime) -> None:
    if not settings.automations_enabled or maintenance_mode.state.enabled:
        return
    config = await db.get(Automation, rule.id)
    if not config or not config.enabled or utc(alert.opened_at) < utc(config.activated_at):
        return
    if (
        config.last_queued_at
        and (now - utc(config.last_queued_at)).total_seconds() < config.cooldown_s
    ):
        return
    owner = await db.get(User, config.owner_id)
    if not owner or not owner.is_active or owner.role != "admin":
        return
    exists = await db.scalar(select(AutomationRun.id).where(AutomationRun.alert_id == alert.id))
    pending = await db.scalar(
        select(func.count())
        .select_from(AutomationRun)
        .where(AutomationRun.status.in_(["pending", "running", "awaiting_confirmation"]))
    )
    if exists or (pending is not None and pending >= 32):
        return
    db.add(
        AutomationRun(
            alert_id=alert.id,
            rule_id=rule.id,
            rule_version=rule.version,
            policy_version=config.version,
            kind=config.kind,
            target=config.target,
            status="pending",
            created_at=now,
        )
    )
    config.last_queued_at = now


async def eligible(
    db: AsyncSession, run: AutomationRun, now: datetime
) -> tuple[Automation, AlertRule]:
    config, rule = await db.get(Automation, run.rule_id), await db.get(AlertRule, run.rule_id)
    alert = await db.get(Alert, run.alert_id)
    mode = await db.get(MaintenanceState, 1)
    if (
        not settings.automations_enabled
        or maintenance_mode.state.enabled
        or (mode and mode.enabled)
    ):
        raise HTTPException(423, "Automatisation suspendue")
    if (
        not config
        or not config.enabled
        or config.version != run.policy_version
        or not rule
        or not rule.enabled
        or rule.version != run.rule_version
        or not alert
        or alert.status != "open"
        or rule.observed_state != "firing"
        or quiet(rule, now)
    ):
        raise HTTPException(409, "Condition/politique modifiée")
    for owner_id in (config.owner_id, rule.owner_id):
        owner = await db.get(User, owner_id)
        if not owner or not owner.is_active or owner.role != "admin":
            raise HTTPException(403, "Propriétaire révoqué")
    if (
        not rule.last_sample_at
        or not 0
        <= (now - utc(rule.last_sample_at)).total_seconds()
        <= max(90, 3 * power_policy.interval_s)
        or not 0 <= (now - utc(run.created_at)).total_seconds() <= 900
    ):
        raise HTTPException(409, "Données périmées")
    try:
        if await fingerprint(db, config.kind, config.target) != config.fingerprint:
            raise ValueError("Configuration modifiée")
    except ValueError:
        raise HTTPException(409, "Configuration modifiée") from None
    return config, rule


async def finish(run_id: int, status: str, code: str, owner: int) -> None:
    async with Session() as db:
        row = await db.get(AutomationRun, run_id)
        if row:
            row.status, row.result_code = status, code
            if status != "awaiting_confirmation":
                row.completed_at = datetime.now(UTC)
            db.add(
                Audit(
                    user_id=owner,
                    action="automations.result",
                    target=f"action:{run_id}",
                    status="requested" if status == "awaiting_confirmation" else status,
                )
            )
            await db.commit()


async def tick() -> None:
    if not settings.automations_enabled or maintenance_mode.state.enabled or worker_lock.locked():
        return
    async with worker_lock, lock:
        now = datetime.now(UTC)
        async with Session() as db:
            # running après crash : jamais rejoué. Mono-worker ; aucun run actif sous ce verrou.
            for row in await db.scalars(
                select(AutomationRun).where(AutomationRun.status == "running").limit(32)
            ):
                row.status, row.result_code, row.completed_at = "unknown", "unknown_outcome", now
                db.add(
                    Audit(action="automations.result", target=f"action:{row.id}", status="unknown")
                )
            for row in await db.scalars(
                select(AutomationRun)
                .where(
                    AutomationRun.status == "awaiting_confirmation",
                    AutomationRun.created_at < now - timedelta(seconds=900),
                )
                .limit(32)
            ):
                row.status, row.result_code, row.completed_at = "skipped", "expired", now
            ids = list(
                await db.scalars(
                    select(AutomationRun.id)
                    .where(AutomationRun.status == "pending")
                    .order_by(AutomationRun.id)
                    .limit(4)
                )
            )
            await db.commit()
        for run_id in ids:
            async with Session() as db:
                run = await db.get(AutomationRun, run_id)
                if not run or run.status != "pending":
                    continue
                try:
                    config, _ = await eligible(db, run, now)
                except HTTPException:
                    run.status, run.result_code, run.completed_at = "skipped", "ineligible", now
                    db.add(
                        Audit(
                            action="automations.result", target=f"action:{run_id}", status="skipped"
                        )
                    )
                    await db.commit()
                    continue
                owner, kind, target = config.owner_id, config.kind, config.target
                run.status = "running"
                db.add(
                    Audit(
                        user_id=owner,
                        action="automations.run",
                        target=f"action:{run_id}",
                        status="requested",
                    )
                )
                await db.commit()
            try:
                if kind == "cleanup":
                    result, code = "awaiting_confirmation", "preview_required"
                elif kind.startswith("power."):
                    await mutate(kind.split(".")[1], owner, None, admin_only=True, automatic=True)
                    result, code = "ok", "applied"
                else:
                    async with asyncio.timeout(3):
                        live, _, _ = parse_service(await actions.runner("sv", "status", target))
                    if live not in {"up", "down"}:
                        raise HTTPException(409, "État inconnu")
                    await actions.execute(
                        target,
                        "restart",
                        owner,
                        None,
                        expected_state="up" if live == "up" else "down",
                        admin_only=True,
                        automatic=True,
                    )
                    result, code = "ok", "applied"
            except asyncio.CancelledError:
                await asyncio.shield(finish(run_id, "unknown", "cancelled", owner))
                raise
            except Exception:
                result, code = "failed", "action_failed"
            await finish(run_id, result, code, owner)


@router.post("/runs/{run_id}/preview")
async def preview(run_id: int, user: Operator) -> dict[str, object]:
    async with lock, Session() as db:
        run = await db.get(AutomationRun, run_id)
        if not run or run.kind != "cleanup" or run.status != "awaiting_confirmation":
            raise HTTPException(409, "Proposition indisponible")
        config, _ = await eligible(db, run, datetime.now(UTC))
        plan = await cleanup.preview(
            user.id,
            PreviewRequest(root=config.target, min_age_hours=config.min_age_hours, recursive=True),
        )
        run.cleanup_token_hash = hashlib.sha256(str(plan["token"]).encode()).hexdigest()
        await db.commit()
        return plan


@router.post("/runs/{run_id}/confirm")
async def confirm(
    run_id: int, body: ExecuteRequest, user: Operator, request: Request
) -> dict[str, int | str]:
    async with lock, Session() as db:
        run = await db.get(AutomationRun, run_id)
        if (
            not run
            or run.status != "awaiting_confirmation"
            or run.cleanup_token_hash != hashlib.sha256(body.token.encode()).hexdigest()
        ):
            raise HTTPException(409, "Aperçu indisponible")
        await eligible(db, run, datetime.now(UTC))
        if not body.confirm:
            raise HTTPException(422, "Confirmation requise")
        run.status = "running"
        db.add(
            Audit(
                user_id=user.id,
                action="automations.confirm",
                target=f"action:{run_id}",
                status="requested",
                ip=request.client.host if request.client else None,
            )
        )
        await db.commit()
        try:
            result = await cleanup.execute(
                user, body, request.client.host if request.client else None
            )
        except asyncio.CancelledError:
            await asyncio.shield(finish(run_id, "unknown", "cancelled", user.id))
            raise
        except Exception:
            await finish(run_id, "failed", "cleanup_failed", user.id)
            raise HTTPException(
                409, "Nettoyage non confirmé ; inspecter avant nouvel essai"
            ) from None
        await finish(run_id, str(result["status"]), "cleanup_result", user.id)
        return result
