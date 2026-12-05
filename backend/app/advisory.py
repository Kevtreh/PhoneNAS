"""Prévisions prudentes et conseils non exécutants à partir de mesures observées."""

import math
from datetime import UTC, datetime, timedelta
from itertools import pairwise

from fastapi import APIRouter
from sqlalchemy import select

from app.core.auth import CurrentUser
from app.core.config import settings
from app.core.database import MetricHour, Session

router = APIRouter(prefix="/api/v1/system/advisory", tags=["advisory"])


def forecast(points: list[tuple[datetime, float]], now: datetime) -> dict[str, object]:
    valid = sorted(
        {
            ts: value for ts, value in points if math.isfinite(value) and value >= 0 and ts <= now
        }.items()
    )
    unknown: dict[str, object] = {
        "days_until_full": None,
        "r_squared": None,
        "reason": "insufficient_data",
    }
    if (
        len(valid) < 24
        or (valid[-1][0] - valid[0][0]).total_seconds() < 86400
        or (now - valid[-1][0]).total_seconds() > 7200
    ):
        return unknown
    if any((b[0] - a[0]).total_seconds() > 10800 for a, b in pairwise(valid)):
        return {**unknown, "reason": "gaps"}
    xs = [(ts - valid[0][0]).total_seconds() / 86400 for ts, _ in valid]
    ys = [value for _, value in valid]
    mx, my = sum(xs) / len(xs), sum(ys) / len(ys)
    variance = sum((x - mx) ** 2 for x in xs)
    slope = sum((x - mx) * (y - my) for x, y in zip(xs, ys, strict=True)) / variance
    total = sum((y - my) ** 2 for y in ys)
    if slope >= 0 or total <= 0:
        return {**unknown, "reason": "not_filling"}
    error = sum((y - (my + slope * (x - mx))) ** 2 for x, y in zip(xs, ys, strict=True))
    r2 = max(0.0, 1 - error / total)
    # Extrapolation depuis le dernier espace réellement disponible, pas un intercept fictif.
    remaining = max(0.0, ys[-1] + slope * (now - valid[-1][0]).total_seconds() / 86400)
    days = remaining / -slope
    if r2 < 0.7 or days > 3650:
        return {**unknown, "r_squared": round(r2, 3), "reason": "unreliable"}
    return {
        "days_until_full": round(days, 2),
        "r_squared": round(r2, 3),
        "reason": "linear_estimate",
    }


def battery_advice(rows: list[tuple[datetime, float, int]], now: datetime) -> bool:
    # 72 heures COMPLÈTES consécutives, au moins 60 mesures/h (profil max 60 s).
    end = now.replace(minute=0, second=0, microsecond=0)
    hours = {ts: (minimum, count) for ts, minimum, count in rows}
    return all(
        (end - timedelta(hours=i)) in hours
        and hours[end - timedelta(hours=i)][0] >= 99.5
        and hours[end - timedelta(hours=i)][1] >= 60
        for i in range(1, 73)
    )


@router.get("")
async def advice(user: CurrentUser) -> dict[str, object]:
    from app.monitoring import collector

    now = datetime.now(UTC)
    keys = [
        "storage.free_bytes",
        *(f"storage_{i}.free_bytes" for i in range(min(8, len(settings.storage_paths)))),
    ]
    async with Session() as db:
        rows = list(
            await db.scalars(
                select(MetricHour)
                .where(
                    MetricHour.metric_key.in_([*keys, "battery.percentage"]),
                    MetricHour.ts >= now - timedelta(days=7),
                    MetricHour.ts <= now,
                )
                .order_by(MetricHour.ts.desc())
                .limit(2000)
            )
        )
    storage = [
        {
            "source": key.split(".")[0],
            "forecast": forecast(
                [(row.ts.replace(tzinfo=UTC), row.avg) for row in rows if row.metric_key == key],
                now,
            ),
        }
        for key in keys
    ]
    recommendations = []
    sample = collector.history[-1] if collector.history else None
    fresh = bool(sample and 0 <= (now - sample.timestamp).total_seconds() <= 180)
    battery_history = battery_advice(
        [
            (r.ts.replace(tzinfo=UTC), r.minimum, r.count)
            for r in rows
            if r.metric_key == "battery.percentage"
        ],
        now,
    )
    current_battery = (
        (sample.metrics.get("battery") or {}).get("percentage") if sample and fresh else None
    )
    if battery_history and isinstance(current_battery, (int, float)) and current_battery >= 99.5:
        recommendations.append(
            "Batterie observée à 100 % pendant 72 h : "
            "envisager une limite de charge manuelle compatible avec le téléphone."
        )
    if sample and fresh:
        thermal = (sample.metrics.get("thermal") or {}).get("max_celsius")
        if isinstance(thermal, (int, float)) and thermal >= 60:
            recommendations.append(
                "Température élevée : envisager Éco, réduire les tâches lourdes "
                "et vérifier la ventilation."
            )
        for key in keys:
            used = (sample.metrics.get(key.split(".")[0]) or {}).get("used_percent")
            if isinstance(used, (int, float)) and used >= 90:
                recommendations.append(
                    f"{key.split('.')[0]} presque plein : examiner les fichiers "
                    "et utiliser un aperçu avant nettoyage."
                )
    return {
        "timestamp": now,
        "sample_stale": not fresh,
        "storage": storage,
        "recommendations": recommendations,
        "battery_history_sufficient": battery_history,
    }
