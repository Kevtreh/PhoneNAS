"""Règle de température et notification Telegram, sans journaliser de secret."""

import time
from collections.abc import Callable

import httpx


class TemperatureAlert:
    def __init__(
        self,
        threshold: float = 60,
        cooldown_s: float = 900,
        clock: Callable[[], float] = time.monotonic,
        duration_s: float = 0,
    ) -> None:
        self.threshold = threshold
        self.cooldown_s = cooldown_s
        self.clock = clock
        self.duration_s = duration_s
        self.exceeded_since: float | None = None
        self.last_sent: float | None = None
        self.locked = False

    async def evaluate(
        self, value: float | None, token: str, chat_id: str, client: httpx.AsyncClient
    ) -> str:
        if value is None or value < self.threshold:
            self.exceeded_since = None
            return "normal" if value is not None else "unavailable"
        now = self.clock()
        if self.exceeded_since is None:
            self.exceeded_since = now
        if now - self.exceeded_since < self.duration_s:
            return "pending"
        if self.locked or (self.last_sent is not None and now - self.last_sent < self.cooldown_s):
            return "cooldown"
        if not token or not chat_id:
            return "unconfigured"
        self.locked = True
        try:
            # Anti-spam également en cas d'erreur réseau : pas de boucle de retries.
            self.last_sent = now
            response = await client.post(
                f"https://api.telegram.org/bot{token}/sendMessage",
                json={"chat_id": chat_id, "text": "PhoneNAS : seuil de température dépassé."},
                timeout=5,
            )
            if response.status_code != 200:
                return "failed"
            data = response.json()
            return "sent" if isinstance(data, dict) and data.get("ok") is True else "failed"
        except (httpx.HTTPError, ValueError):
            return "failed"
        finally:
            self.locked = False
