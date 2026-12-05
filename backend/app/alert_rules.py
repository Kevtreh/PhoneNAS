"""Règles à catalogue d'opérateurs fermé ; épisodes et outbox dans le lot métriques."""

import asyncio
import math
import operator as compare
from datetime import UTC, datetime
from typing import Annotated, Literal

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from pydantic import BaseModel, ConfigDict, Field, ValidationError, model_validator
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.auth import CurrentUser, require_admin
from app.core.config import settings
from app.core.database import Alert, AlertRule, Audit, NotificationDelivery, Session, User
from app.notification_channels import email_ready, sms_ready
from app.power import policy
from app.providers.collector import Snapshot
from app.service_actions import operator

router = APIRouter(prefix="/api/v1/alerts", tags=["alerts"])
lock = asyncio.Lock()
Admin = Annotated[User, Depends(require_admin)]
Operator = Annotated[User, Depends(operator)]
OPERATORS = {
    "gt": compare.gt,
    "ge": compare.ge,
    "lt": compare.lt,
    "le": compare.le,
    "eq": compare.eq,
    "ne": compare.ne,
}


def utc(value: datetime) -> datetime:
    return value.replace(tzinfo=UTC) if value.tzinfo is None else value.astimezone(UTC)


def quiet(rule: AlertRule, now: datetime) -> bool:
    if rule.severity == "critical":
        return False
    start, end = rule.quiet_start, rule.quiet_end
    if start is None or end is None:
        return False
    hour = utc(now).hour
    return start <= hour < end if start < end else hour >= start or hour < end


class RuleBody(BaseModel):
    model_config = ConfigDict(extra="forbid")
    name: str = Field(min_length=1, max_length=64, pattern=r"^[A-Za-z0-9_. -]+$")
    metric_key: str = Field(max_length=192, pattern=r"^[a-z][a-z0-9_]*\.[A-Za-z0-9_.-]+$")
    operator: Literal["gt", "ge", "lt", "le", "eq", "ne"] = "ge"
    threshold: float = Field(allow_inf_nan=False, ge=-1e15, le=1e15)
    hysteresis: float = Field(default=0, allow_inf_nan=False, ge=0, le=1e15)
    duration_s: int = Field(default=0, ge=0, le=86400)
    cooldown_s: int = Field(default=900, ge=60, le=86400)
    severity: Literal["info", "warning", "critical"] = "warning"
    channels: list[Literal["telegram", "ntfy", "email", "sms"]] = Field(
        default_factory=list, max_length=4
    )
    enabled: bool = False
    quiet_start: int | None = Field(default=None, ge=0, le=23)
    quiet_end: int | None = Field(default=None, ge=0, le=23)

    @model_validator(mode="after")
    def check_policy(self) -> "RuleBody":
        if (self.quiet_start is None) != (self.quiet_end is None):
            raise ValueError("Renseigner les deux bornes de silence")
        if self.quiet_start is not None and self.quiet_start == self.quiet_end:
            raise ValueError("Bornes de silence identiques interdites")
        if self.hysteresis and self.operator in {"eq", "ne"}:
            raise ValueError("Hystérésis réservée aux inégalités")
        if len(set(self.channels)) != len(self.channels):
            raise ValueError("Canaux dupliqués")
        return self


class RuleView(RuleBody):
    model_config = ConfigDict(extra="forbid", from_attributes=True)
    id: int
    version: int
    observed_state: str


class AlertView(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    rule_id: int
    rule_version: int
    metric_key: str
    operator: str
    threshold: float
    value: float
    severity: str
    status: str
    opened_at: datetime
    resolved_at: datetime | None
    resolution_reason: str | None
    acked_by: int | None


class DeliveryView(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    alert_id: int
    channel: str
    status: str
    created_at: datetime
    attempted_at: datetime | None
    completed_at: datetime | None
    result_code: str | None


def close(alert: Alert, at: datetime, reason: str) -> None:
    alert.status = "resolved"
    alert.resolved_at = at
    alert.resolution_reason = reason


async def evaluate_batch(db: AsyncSession, samples: list[Snapshot], now: datetime) -> None:
    """Appelant garde lock et commit : aucun envoi réseau dans cette transaction."""
    rules = list(
        await db.scalars(
            select(AlertRule)
            .join(User, AlertRule.owner_id == User.id)
            .where(AlertRule.enabled.is_(True), User.is_active.is_(True), User.role == "admin")
            .order_by(AlertRule.id)
            .limit(32)
        )
    )
    pending = (
        await db.scalar(
            select(func.count())
            .select_from(NotificationDelivery)
            .where(NotificationDelivery.status.in_(["pending", "sending"]))
        )
        or 0
    )
    for rule in rules:
        try:
            RuleView.model_validate(rule)
        except ValidationError:
            rule.pending_since, rule.observed_state = None, "invalid"
            continue
        active = await db.scalar(
            select(Alert)
            .where(Alert.rule_id == rule.id, Alert.status.in_(["open", "acknowledged"]))
            .order_by(Alert.id.desc())
            .limit(1)
        )
        processed = False
        for sample in sorted(samples, key=lambda item: utc(item.timestamp)):
            at = utc(sample.timestamp)
            if (
                at > now
                or at < utc(rule.activated_at)
                or (rule.last_sample_at and at <= utc(rule.last_sample_at))
            ):
                continue
            processed = True
            if rule.last_sample_at and (at - utc(rule.last_sample_at)).total_seconds() > max(
                30, policy.interval_s * 3
            ):
                rule.pending_since = None
            rule.last_sample_at = at
            provider, key = rule.metric_key.split(".", 1)
            value = (sample.metrics.get(provider) or {}).get(key)
            if (
                not isinstance(value, (int, float))
                or isinstance(value, bool)
                or not math.isfinite(value)
            ):
                rule.pending_since = None
                rule.observed_state = "unknown"
                continue
            threshold = rule.threshold
            if active:
                if rule.operator in {"gt", "ge"}:
                    threshold -= rule.hysteresis
                elif rule.operator in {"lt", "le"}:
                    threshold += rule.hysteresis
            if not OPERATORS[rule.operator](value, threshold):
                rule.pending_since = None
                rule.observed_state = "normal"
                if active:
                    close(active, at, "condition_cleared")
                    active = None
                continue
            if rule.pending_since is None:
                rule.pending_since = at
            if (at - utc(rule.pending_since)).total_seconds() < rule.duration_s:
                rule.observed_state = "pending"
                continue
            rule.observed_state = "firing"
            if active is None:
                active = Alert(
                    rule_id=rule.id,
                    rule_version=rule.version,
                    metric_key=rule.metric_key,
                    operator=rule.operator,
                    threshold=rule.threshold,
                    value=float(value),
                    severity=rule.severity,
                    status="open",
                    opened_at=at,
                )
                db.add(active)
                await db.flush()
                db.add(
                    Audit(
                        user_id=rule.owner_id,
                        action="alerts.open",
                        target=f"alert:{active.id}",
                        status="ok",
                    )
                )
        if (
            processed
            and active
            and active.status == "open"
            and rule.observed_state == "firing"
            and not quiet(rule, now)
        ):
            from app.automations import enqueue

            await enqueue(db, rule, active, now)
        if (
            not processed
            or not active
            or active.status != "open"
            or rule.observed_state != "firing"
            or not settings.notifications_enabled
            or quiet(rule, now)
            or not rule.channels
        ):
            continue
        if (
            rule.last_attempt_at
            and (now - utc(rule.last_attempt_at)).total_seconds() < rule.cooldown_s
        ):
            continue
        queued = False
        for channel in rule.channels:
            exists = await db.scalar(
                select(NotificationDelivery.id)
                .where(
                    NotificationDelivery.alert_id == active.id,
                    NotificationDelivery.channel == channel,
                    NotificationDelivery.status.in_(["pending", "sending"]),
                )
                .limit(1)
            )
            if exists or pending >= 128:
                continue
            db.add(
                NotificationDelivery(
                    alert_id=active.id, channel=channel, status="pending", created_at=now
                )
            )
            pending += 1
            queued = True
        if queued:
            rule.last_attempt_at = now


async def save_rule(body: RuleBody, user: User, ip: str | None, rule_id: int | None) -> RuleView:
    async with lock, Session() as db:
        actor = await db.get(User, user.id)
        if not actor or not actor.is_active or actor.role != "admin":
            raise HTTPException(403, "Droits administrateur requis")
        rule = await db.get(AlertRule, rule_id) if rule_id is not None else None
        if rule_id is not None and rule is None:
            raise HTTPException(404, "Règle absente")
        now = datetime.now(UTC)
        if rule is None:
            count = await db.scalar(select(func.count()).select_from(AlertRule))
            if count is not None and count >= 32:
                raise HTTPException(409, "Maximum 32 règles")
            rule = AlertRule(owner_id=user.id, version=1)
            db.add(rule)
        else:
            episodes = await db.scalars(
                select(Alert).where(
                    Alert.rule_id == rule.id, Alert.status.in_(["open", "acknowledged"])
                )
            )
            for episode in episodes:
                close(episode, now, "rule_changed")
            rule.version += 1
        for key, value in body.model_dump().items():
            setattr(rule, key, value)
        rule.owner_id = user.id
        rule.activated_at, rule.pending_since, rule.last_sample_at = now, None, None
        rule.observed_state = "unknown"
        try:
            await db.flush()
            db.add(
                Audit(
                    user_id=user.id,
                    action="alerts.rule.save",
                    target=f"rule:{rule.id}",
                    status="ok",
                    ip=ip,
                )
            )
            await db.commit()
        except IntegrityError:
            await db.rollback()
            raise HTTPException(409, "Nom de règle déjà utilisé") from None
        return RuleView.model_validate(rule)


@router.get("/rules", response_model=list[RuleView])
async def rules(user: CurrentUser) -> list[RuleView]:
    async with Session() as db:
        return [
            RuleView.model_validate(row)
            for row in await db.scalars(select(AlertRule).order_by(AlertRule.id).limit(32))
        ]


@router.post("/rules", response_model=RuleView, status_code=201)
async def create(body: RuleBody, user: Admin, request: Request) -> RuleView:
    return await save_rule(body, user, request.client.host if request.client else None, None)


@router.put("/rules/{rule_id}", response_model=RuleView)
async def edit(rule_id: int, body: RuleBody, user: Admin, request: Request) -> RuleView:
    return await save_rule(body, user, request.client.host if request.client else None, rule_id)


@router.get("", response_model=list[AlertView])
async def alerts(
    user: CurrentUser,
    before: int | None = Query(None, gt=0),
    status: Literal["open", "acknowledged", "resolved"] | None = None,
    severity: Literal["info", "warning", "critical"] | None = None,
) -> list[AlertView]:
    async with Session() as db:
        query = select(Alert).order_by(Alert.id.desc()).limit(100)
        if before is not None:
            query = query.where(Alert.id < before)
        if status is not None:
            query = query.where(Alert.status == status)
        if severity is not None:
            query = query.where(Alert.severity == severity)
        return [AlertView.model_validate(row) for row in await db.scalars(query)]


async def change_state(alert_id: int, user: User, ip: str | None, resolve: bool) -> AlertView:
    async with lock, Session() as db:
        actor = await db.get(User, user.id)
        if not actor or not actor.is_active or actor.role not in {"admin", "operator"}:
            raise HTTPException(403, "Droits opérateur requis")
        alert = await db.get(Alert, alert_id)
        if alert is None:
            raise HTTPException(404, "Alerte absente")
        if alert.status == "resolved":
            raise HTTPException(409, "Alerte déjà résolue")
        if resolve:
            close(alert, datetime.now(UTC), "manual")
        elif alert.status == "open":
            alert.status, alert.acked_by = "acknowledged", user.id
        db.add(
            Audit(
                user_id=user.id,
                action="alerts.resolve" if resolve else "alerts.ack",
                target=f"alert:{alert.id}",
                status="ok",
                ip=ip,
            )
        )
        await db.commit()
        return AlertView.model_validate(alert)


@router.post("/{alert_id}/ack", response_model=AlertView)
async def ack(alert_id: int, user: Operator, request: Request) -> AlertView:
    return await change_state(
        alert_id, user, request.client.host if request.client else None, False
    )


@router.post("/{alert_id}/resolve", response_model=AlertView)
async def resolve(alert_id: int, user: Operator, request: Request) -> AlertView:
    return await change_state(alert_id, user, request.client.host if request.client else None, True)


@router.get("/deliveries", response_model=list[DeliveryView])
async def deliveries(
    user: CurrentUser, before: int | None = Query(None, gt=0)
) -> list[DeliveryView]:
    async with Session() as db:
        query = select(NotificationDelivery).order_by(NotificationDelivery.id.desc()).limit(100)
        if before is not None:
            query = query.where(NotificationDelivery.id < before)
        return [DeliveryView.model_validate(row) for row in await db.scalars(query)]


@router.get("/channels")
async def channels(user: CurrentUser) -> dict[str, object]:
    return {
        "email_configured": email_ready(),
        "sms_configured": sms_ready(),
        "enabled": settings.notifications_enabled,
        "telegram_configured": bool(settings.telegram_bot_token and settings.telegram_chat_id),
        "ntfy_configured": bool(settings.ntfy_url),
    }
