"""Outbox bornée : intention durable avant HTTP, secrets uniquement en environnement."""

import asyncio
import logging
from datetime import UTC, datetime, timedelta
from urllib.parse import urlsplit

import httpx
from sqlalchemy import select, update

from app.alert_rules import quiet, utc
from app.core.config import settings
from app.core.database import Alert, AlertRule, NotificationDelivery, Session, User
from app.notification_channels import email_send, sms_send
from app.power import policy

# httpx journalise les URLs Telegram (qui contiennent le token) au niveau INFO.
# Les diagnostics HTTP détaillés ne doivent pas atteindre les logs applicatifs.
logging.getLogger("httpx").disabled = True
logging.getLogger("httpcore").addHandler(logging.NullHandler())
logging.getLogger("httpcore").propagate = False
lock = asyncio.Lock()
worker_status = "disabled"


async def send(
    channel: str, alert_id: int | list[int], client: httpx.AsyncClient
) -> tuple[str, str]:
    ids = alert_id if isinstance(alert_id, list) else [alert_id]
    text = (
        f"PhoneNAS : alerte {ids[0]} active. Consulter la console."
        if len(ids) == 1
        else "PhoneNAS : alertes "
        + ", ".join(map(str, ids[:8]))
        + " actives. Consulter la console."
    )
    return await send_text(channel, text, client)


async def send_text(channel: str, text: str, client: httpx.AsyncClient) -> tuple[str, str]:
    """Texte construit en interne exclusivement, jamais issu du navigateur."""
    try:
        if channel == "email":
            return await asyncio.to_thread(email_send, text)
        if channel == "sms":
            return await sms_send(text)
        if channel == "telegram":
            if not settings.telegram_bot_token or not settings.telegram_chat_id:
                return "failed", "unconfigured"
            response = await client.post(
                f"https://api.telegram.org/bot{settings.telegram_bot_token}/sendMessage",
                json={"chat_id": settings.telegram_chat_id, "text": text},
                timeout=5,
                follow_redirects=False,
            )
            if response.status_code != 200:
                return "failed", "http_error"
            data = response.json()
            return (
                ("sent", "ok")
                if isinstance(data, dict) and data.get("ok") is True
                else ("failed", "invalid_response")
            )
        if channel == "ntfy":
            url = urlsplit(settings.ntfy_url)
            if (
                url.scheme != "https"
                or not url.hostname
                or url.username
                or url.password
                or url.query
                or url.fragment
                or url.path in {"", "/"}
            ):
                return "failed", "unconfigured"
            headers = {"Title": "PhoneNAS"}
            if settings.ntfy_token:
                headers["Authorization"] = f"Bearer {settings.ntfy_token}"
            response = await client.post(
                settings.ntfy_url,
                content=text.encode(),
                headers=headers,
                timeout=5,
                follow_redirects=False,
            )
            return ("sent", "ok") if 200 <= response.status_code < 300 else ("failed", "http_error")
        return "failed", "unconfigured"
    except httpx.TimeoutException:
        return "unknown", "timeout"
    except (httpx.HTTPError, httpx.InvalidURL, ValueError):
        return "failed", "transport_error"


def ineligible(
    alert: Alert, rule: AlertRule, owner: User | None, delivery: NotificationDelivery, now: datetime
) -> str | None:
    if alert.status != "open":
        return "alert_not_open"
    if not rule.enabled or rule.version != alert.rule_version:
        return "rule_changed"
    if not owner or not owner.is_active or owner.role != "admin":
        return "owner_inactive"
    if delivery.channel not in rule.channels:
        return "channel_removed"
    if quiet(rule, now):
        return "quiet_hours"
    if rule.observed_state != "firing":
        return "not_firing"
    age = (now - utc(rule.last_sample_at)).total_seconds() if rule.last_sample_at else float("inf")
    if age < 0 or age > max(90, policy.interval_s * 3):
        return "stale_value"
    return None


async def complete(delivery_id: int, status: str, code: str, now: datetime) -> None:
    async with Session() as db:
        await db.execute(
            update(NotificationDelivery)
            .where(NotificationDelivery.id == delivery_id)
            .values(status=status, result_code=code, completed_at=now)
        )
        await db.commit()


async def dispatch(client: httpx.AsyncClient, now: datetime | None = None) -> None:
    if not bool(settings.notifications_enabled) or lock.locked():
        return
    now = now or datetime.now(UTC)
    async with lock:
        async with Session() as db:
            # Pas de replay automatique d'un envoi dont l'issue est inconnue après crash.
            await db.execute(
                update(NotificationDelivery)
                .where(
                    NotificationDelivery.status == "sending",
                    NotificationDelivery.attempted_at < now - timedelta(seconds=120),
                )
                .values(status="unknown", completed_at=now, result_code="unknown_outcome")
            )
            ids = list(
                await db.scalars(
                    select(NotificationDelivery.id)
                    .where(NotificationDelivery.status == "pending")
                    .order_by(NotificationDelivery.id)
                    .limit(8)
                )
            )
            await db.commit()
        groups: dict[str, list[tuple[int, int]]] = {}
        for delivery_id in ids:
            if not settings.notifications_enabled:
                break
            async with Session() as db:
                delivery = await db.get(NotificationDelivery, delivery_id)
                if not delivery or delivery.status != "pending":
                    continue
                alert = await db.get(Alert, delivery.alert_id)
                rule = await db.get(AlertRule, alert.rule_id) if alert else None
                owner = await db.get(User, rule.owner_id) if rule else None
                reason = (
                    ineligible(alert, rule, owner, delivery, now)
                    if alert and rule
                    else "missing_target"
                )
                if reason:
                    delivery.status, delivery.result_code, delivery.completed_at = (
                        "skipped",
                        reason,
                        now,
                    )
                    await db.commit()
                    continue
                # Réservation atomique et durable AVANT l'appel réseau.
                claimed = await db.execute(
                    update(NotificationDelivery)
                    .where(
                        NotificationDelivery.id == delivery_id,
                        NotificationDelivery.status == "pending",
                    )
                    .values(status="sending", attempted_at=now)
                    .returning(NotificationDelivery.id)
                )
                if claimed.scalar_one_or_none() is None:
                    continue
                channel, alert_id = delivery.channel, delivery.alert_id
                await db.commit()
            groups.setdefault(channel, []).append((delivery_id, alert_id))
        for channel, items in groups.items():
            if not settings.notifications_enabled:
                for delivery_id, _ in items:
                    await complete(
                        delivery_id, "skipped", "disabled_after_claim", datetime.now(UTC)
                    )
                continue
            try:
                async with asyncio.timeout(6):
                    status, code = await send(channel, [alert_id for _, alert_id in items], client)
            except TimeoutError:
                status, code = "unknown", "timeout"
            except asyncio.CancelledError:
                for delivery_id, _ in items:
                    await asyncio.shield(
                        complete(delivery_id, "unknown", "cancelled", datetime.now(UTC))
                    )
                raise
            for delivery_id, _ in items:
                await complete(delivery_id, status, code, datetime.now(UTC))


async def loop() -> None:
    global worker_status
    async with httpx.AsyncClient(trust_env=False, follow_redirects=False) as client:
        while True:
            try:
                await dispatch(client)
                from app.notification_tests import dispatch as dispatch_tests

                await dispatch_tests(client)
                worker_status = "ok" if settings.notifications_enabled else "disabled"
            except Exception:
                if worker_status != "unavailable":
                    logging.getLogger(__name__).warning("notifications_unavailable")
                worker_status = "unavailable"
            await asyncio.sleep(15)
