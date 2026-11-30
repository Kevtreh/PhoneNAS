"""Interface commune des providers de métriques (cahier §9.3).

Chaque source de données (CPU, RAM, thermique, batterie…) est encapsulée dans
un provider isolé : timeout propre, valeur ``None`` si indisponible, jamais de
blocage du cycle de collecte.
"""

from typing import Protocol, runtime_checkable

MetricValue = float | int | str | None
MetricsDict = dict[str, MetricValue]


@runtime_checkable
class MetricProvider(Protocol):
    """Contrat implémenté par tous les providers (android/ et linux/)."""

    name: str
    timeout_s: float

    async def collect(self) -> MetricsDict:
        """Retourne les mesures ; chaque valeur peut être ``None`` si indisponible."""
        ...

    def available(self) -> bool:
        """Vrai si la source de données est accessible sur cette machine."""
        ...
