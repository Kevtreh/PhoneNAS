"""Score explicable, moyenne des seules composantes réellement disponibles."""

import math

from app.providers.base import MetricsDict


def score(metrics: dict[str, MetricsDict | None]) -> MetricsDict:
    result: MetricsDict = {"score": None}
    components: list[float] = []

    def add(name: str, value: object) -> None:
        if isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value):
            rating = round(max(0, min(100, float(value))), 1)
            result[name] = rating
            components.append(rating)
        else:
            result[name] = None

    cpu = (metrics.get("cpu") or {}).get("usage_percent")
    storage = (metrics.get("storage") or {}).get("used_percent")
    thermal = (metrics.get("thermal") or {}).get("max_celsius")
    memory = metrics.get("memory") or {}
    used, total = memory.get("used_bytes"), memory.get("total_bytes")
    add("cpu", 100 - cpu if isinstance(cpu, (int, float)) else None)
    add("storage", 100 - storage if isinstance(storage, (int, float)) else None)
    add("thermal", 100 - max(0, thermal - 40) * 2 if isinstance(thermal, (int, float)) else None)
    add(
        "memory",
        100 * (1 - used / total)
        if isinstance(used, (int, float)) and isinstance(total, (int, float)) and total > 0
        else None,
    )
    if components:
        result["score"] = round(sum(components) / len(components), 1)
    result["available_components"] = len(components)
    return result
