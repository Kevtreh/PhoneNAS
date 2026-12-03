"""Collecte concurrente isolée ; tampon borné, aucune persistance implicite."""

import asyncio
from collections import deque
from collections.abc import Callable, Sequence
from datetime import UTC, datetime

from pydantic import BaseModel

from app.providers.base import MetricProvider, MetricsDict


class Snapshot(BaseModel):
    timestamp: datetime
    metrics: dict[str, MetricsDict | None]


async def collect_one(provider: MetricProvider) -> MetricsDict | None:
    try:
        async with asyncio.timeout(provider.timeout_s):
            return await provider.collect()
    except Exception:
        # Ne pas journaliser les données/chemins éventuellement sensibles du provider.
        # CancelledError n'est pas interceptée : l'arrêt du service reste coopératif.
        return None


class Collector:
    def __init__(
        self,
        providers: Sequence[MetricProvider],
        capacity: int = 720,
        workers: Callable[[], int] = lambda: 4,
    ) -> None:
        if capacity < 1 or len({p.name for p in providers}) != len(providers):
            raise ValueError("Capacité positive et noms de providers uniques requis")
        self.providers = tuple(providers)
        self.workers = workers
        self.history: deque[Snapshot] = deque(maxlen=capacity)
        self.lock = asyncio.Lock()

    async def sample(self) -> Snapshot:
        async with self.lock:
            count = self.workers()
            if not 1 <= count <= 8:
                raise ValueError("Concurrence entre 1 et 8 requise")
            semaphore = asyncio.Semaphore(count)

            async def bounded(provider: MetricProvider) -> MetricsDict | None:
                async with semaphore:
                    return await collect_one(provider)

            results = await asyncio.gather(*(bounded(p) for p in self.providers))
            snapshot = Snapshot(
                timestamp=datetime.now(UTC),
                metrics=dict(zip((p.name for p in self.providers), results, strict=True)),
            )
            self.history.append(snapshot)
            return snapshot
