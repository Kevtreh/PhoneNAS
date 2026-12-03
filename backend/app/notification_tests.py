"""Diagnostics explicites admin : capacité durable bornée, aucun incident synthétique."""

import asyncio
from datetime import UTC, datetime, timedelta
from typing import Annotated, Literal
from urllib.parse import urlsplit

import httpx
from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, ConfigDict
from sqlalchemy import func, select, update

from app.core.auth import require_admin
from app.core.config import settings
from app.core.database import Audit, NotificationTest, Session, User
from app.notification_channels import email_ready, sms_ready
from app.notifications import send_text

router = APIRouter(prefix="/api/v1/notification-tests", tags=["notification-tests"])
Admin = Annotated[User, Depends(require_admin)]
lock = asyncio.Lock()
worker_lock = asyncio.Lock()
Channels = Literal["telegram", "ntfy", "email", "sms"]
MESSAGE = "PhoneNAS : test de notification. Aucun incident déclaré."


class Body(BaseModel):
    model_config = ConfigDict(extra="forbid")
    channel: Channels
    confirm: bool


class View(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    channel: str
    status: str
    requested_at: datetime
    attempted_at: datetime | None
    completed_at: datetime | None
    result_code: str | None


def configured() -> dict[str, bool]:
    try:
        ntfy = urlsplit(settings.ntfy_url)
        port = ntfy.port
        valid_ntfy = bool(
            (port is None or 1 <= port <= 65535)
            and ntfy.scheme == "https"
            and ntfy.hostname
            and not ntfy.username
            and not ntfy.password
            and not ntfy.query
            and not ntfy.fragment
            and ntfy.path not in {"", "/"}
        )
    except ValueError:
        valid_ntfy = False
    return {
        "telegram": bool(settings.telegram_bot_token and settings.telegram_chat_id),
        "ntfy": valid_ntfy,
        "email": email_ready(),
        "sms": sms_ready(),
    }


@router.get("")
async def history(user: Admin) -> dict[str, object]:
    async with Session() as db:
        rows = await db.scalars(
            select(NotificationTest).order_by(NotificationTest.id.desc()).limit(50)
        )
        return {
            "enabled": settings.notifications_enabled and settings.notification_tests_enabled,
            "channels": configured(),
            "items": [View.model_validate(row) for row in rows],
        }


@router.post("", response_model=View, status_code=202)
async def enqueue(body: Body, user: Admin, request: Request) -> View:
    if not body.confirm:
        raise HTTPException(422, "Confirmation explicite requise")
    if not settings.notifications_enabled or not settings.notification_tests_enabled:
        raise HTTPException(403, "Tests de notifications désactivés")
    if not configured()[body.channel]:
        raise HTTPException(409, "Canal non configuré")
    if lock.locked():
        raise HTTPException(409, "Une demande est déjà en cours")
    async with lock, Session() as db:
        actor = await db.get(User, user.id)
        if not actor or not actor.is_active or actor.role != "admin":
            raise HTTPException(403, "Droits administrateur requis")
        now = datetime.now(UTC)
        recent = now - timedelta(seconds=60)
        own = await db.scalar(
            select(NotificationTest.id)
            .where(NotificationTest.owner_id == actor.id, NotificationTest.requested_at > recent)
            .limit(1)
        )
        count = await db.scalar(
            select(func.count())
            .select_from(NotificationTest)
            .where(NotificationTest.requested_at > recent)
        )
        pending = await db.scalar(
            select(func.count())
            .select_from(NotificationTest)
            .where(NotificationTest.status.in_(["pending", "sending"]))
        )
        if own is not None or (count is not None and count >= 3):
            raise HTTPException(
                429, "Un test par compte/minute, trois globalement", headers={"Retry-After": "60"}
            )
        if pending is not None and pending >= 8:
            raise HTTPException(429, "File de tests pleine")
        row = NotificationTest(
            owner_id=actor.id, channel=body.channel, status="pending", requested_at=now
        )
        db.add(row)
        await db.flush()
        db.add(
            Audit(
                user_id=actor.id,
                action="notifications.test",
                target=f"test:{row.id}",
                status="requested",
                ip=request.client.host if request.client else None,
            )
        )
        await db.commit()
        return View.model_validate(row)


async def finish(delivery_id: int, result: str, code: str) -> None:
    async with Session() as db:
        row = await db.get(NotificationTest, delivery_id)
        if not row or row.status not in {"pending", "sending"}:
            return
        row.status, row.result_code, row.completed_at = result, code, datetime.now(UTC)
        db.add(
            Audit(
                user_id=row.owner_id,
                action="notifications.test.result",
                target=f"test:{row.id}",
                status=result,
            )
        )
        await db.commit()


async def dispatch(client: httpx.AsyncClient, now: datetime | None = None) -> None:
    if (
        not bool(settings.notifications_enabled)
        or not bool(settings.notification_tests_enabled)
        or worker_lock.locked()
    ):
        return
    now = now or datetime.now(UTC)
    async with worker_lock:
        async with Session() as db:
            abandoned = (
                await db.execute(
                    update(NotificationTest)
                    .where(
                        NotificationTest.status == "sending",
                        NotificationTest.attempted_at < now - timedelta(seconds=120),
                    )
                    .values(status="unknown", result_code="unknown_outcome", completed_at=now)
                    .returning(NotificationTest.id, NotificationTest.owner_id)
                )
            ).all()
            for delivery_id, owner_id in abandoned:
                db.add(
                    Audit(
                        user_id=owner_id,
                        action="notifications.test.result",
                        target=f"test:{delivery_id}",
                        status="unknown",
                    )
                )
            ids = list(
                await db.scalars(
                    select(NotificationTest.id)
                    .where(NotificationTest.status == "pending")
                    .order_by(NotificationTest.id)
                    .limit(4)
                )
            )
            await db.commit()
        for delivery_id in ids:
            async with Session() as db:
                row = await db.get(NotificationTest, delivery_id)
                if not row or row.status != "pending":
                    continue
                actor = await db.get(User, row.owner_id)
                enabled = settings.notifications_enabled and settings.notification_tests_enabled
                # Expiration indépendante du flag pour ne pas rejouer une intention ancienne.
                age = (now - row.requested_at.replace(tzinfo=UTC)).total_seconds()
                reason = (
                    "disabled"
                    if not enabled
                    else "owner_inactive"
                    if not actor or not actor.is_active or actor.role != "admin"
                    else "expired"
                    if not 0 <= age <= 120
                    else "unconfigured"
                    if not configured().get(row.channel, False)
                    else None
                )
                if reason:
                    await db.close()
                    await finish(delivery_id, "skipped", reason)
                    continue
                claimed = await db.execute(
                    update(NotificationTest)
                    .where(NotificationTest.id == delivery_id, NotificationTest.status == "pending")
                    .values(status="sending", attempted_at=now)
                    .returning(NotificationTest.id)
                )
                if claimed.scalar_one_or_none() is None:
                    continue
                channel = row.channel
                await db.commit()
            # Intention durable et consommée avant HTTP/SMTP/SMS ; aucun replay automatique.
            if not settings.notifications_enabled or not settings.notification_tests_enabled:
                await finish(delivery_id, "skipped", "disabled_after_claim")
                continue
            try:
                async with asyncio.timeout(6):
                    result, code = await send_text(channel, MESSAGE, client)
            except TimeoutError:
                result, code = "unknown", "timeout"
            except asyncio.CancelledError:
                await asyncio.shield(finish(delivery_id, "unknown", "cancelled"))
                raise
            await finish(delivery_id, result, code)
