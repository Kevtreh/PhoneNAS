"""Persistance SQLite transactionnelle, idempotence et moyennes pondérées."""

import math
from collections import defaultdict
from collections.abc import Iterable
from datetime import UTC, datetime, timedelta
from typing import cast

from sqlalchemy import delete, func, select
from sqlalchemy.dialects.sqlite import insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import Metric, MetricDay, MetricHour, MetricMinute, MetricSample
from app.providers.collector import Snapshot

Aggregate = type[MetricMinute] | type[MetricHour] | type[MetricDay]


def bucket(ts: datetime, seconds: int) -> datetime:
    return datetime.fromtimestamp(int(ts.timestamp()) // seconds * seconds, UTC)


async def write_samples(db: AsyncSession, samples: list[Snapshot], now: datetime) -> None:
    """Appelant responsable du commit : brut et agrégats réussissent ensemble.

    L'insertion conditionnelle par clé protège les retries après un commit dont
    l'accusé de réception serait perdu. None, bool, chaînes et NaN sont exclus.
    """
    groups: dict[tuple[datetime, str], list[float]]
    for sample in samples:
        numeric = []
        for provider, metrics in sample.metrics.items():
            for key, value in (metrics or {}).items():
                if (
                    isinstance(value, (int, float))
                    and not isinstance(value, bool)
                    and math.isfinite(value)
                ):
                    metric_key = f"{provider}.{key}"
                    if len(metric_key) > 192:
                        raise ValueError("Nom de métrique trop long")
                    numeric.append(
                        {"ts": sample.timestamp, "metric_key": metric_key, "value": float(value)}
                    )
        if not numeric:
            continue
        # INSERT ... RETURNING ne retourne que les échantillons nouvellement insérés.
        inserted = (
            await db.execute(
                insert(MetricSample)
                .values(numeric)
                .on_conflict_do_nothing(index_elements=[MetricSample.ts, MetricSample.metric_key])
                .returning(MetricSample.ts, MetricSample.metric_key, MetricSample.value)
            )
        ).all()
        for model, seconds in ((MetricMinute, 60), (MetricHour, 3600), (MetricDay, 86400)):
            groups = defaultdict(list)
            for ts, key, value in inserted:
                # SQLite restitue des datetime naïves : les colonnes sont toujours UTC.
                groups[(bucket(ts.replace(tzinfo=UTC), seconds), key)].append(value)
            for (ts, key), values in groups.items():
                statement = insert(model).values(
                    ts=ts,
                    metric_key=key,
                    avg=sum(values) / len(values),
                    minimum=min(values),
                    maximum=max(values),
                    count=len(values),
                )
                new = statement.excluded
                await db.execute(
                    statement.on_conflict_do_update(
                        index_elements=[model.ts, model.metric_key],
                        set_={
                            "avg": (model.avg * model.count + new.avg * new.count)
                            / (model.count + new.count),
                            "minimum": func.min(model.minimum, new.minimum),
                            "maximum": func.max(model.maximum, new.maximum),
                            "count": model.count + new.count,
                        },
                    )
                )
    for table, delta in (
        (Metric, timedelta(hours=24)),
        (MetricSample, timedelta(hours=24)),
        (MetricMinute, timedelta(days=14)),
        (MetricHour, timedelta(days=365)),
    ):
        await db.execute(delete(table).where(table.ts < now - delta))
    # metric_1d : rétention illimitée, conformément au cahier §9.5.


async def history(db: AsyncSession, hours: int, now: datetime) -> list[dict[str, object]]:
    """Vue compatible Snapshot ; moyennes pour les longues périodes, pas de zéros inventés."""
    if hours <= 24:
        legacy = await db.scalars(
            select(Metric)
            .where(Metric.ts >= now - timedelta(hours=hours))
            .order_by(Metric.ts)
            .limit(17280)
        )
        return [row.payload for row in legacy]
    model: Aggregate = MetricMinute if hours <= 24 * 14 else MetricHour
    rows = await db.scalars(
        select(model)
        .where(model.ts >= now - timedelta(hours=hours))
        .order_by(model.ts, model.metric_key)
    )
    snapshots: dict[datetime, Snapshot] = {}
    for row in cast(Iterable[MetricMinute | MetricHour | MetricDay], rows):
        ts = row.ts.replace(tzinfo=UTC)
        sample = snapshots.setdefault(ts, Snapshot(timestamp=ts, metrics={}))
        provider, key = row.metric_key.split(".", 1)
        values = sample.metrics.setdefault(provider, {})
        if values is not None:
            values[key] = row.avg
    return [sample.model_dump(mode="json") for sample in snapshots.values()]
