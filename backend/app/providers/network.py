"""Débits calculés par delta monotone ; absence Android != débit nul."""

import asyncio
import time
from collections.abc import Callable
from pathlib import Path

from app.providers.base import MetricsDict
from app.providers.system import read_text


class NetworkProvider:
    name = "network"
    timeout_s = 1.0

    def __init__(
        self, proc: Path = Path("/proc"), clock: Callable[[], float] = time.monotonic
    ) -> None:
        self.proc = proc
        self.clock = clock
        self.previous: tuple[float, dict[str, tuple[int, int]]] | None = None

    def available(self) -> bool:
        return read_text(self.proc / "net" / "dev") is not None

    async def collect(self) -> MetricsDict:
        text = await asyncio.to_thread(read_text, self.proc / "net" / "dev")
        now = self.clock()
        result: MetricsDict = {
            "rx_bytes_s": None,
            "tx_bytes_s": None,
            "latency_ms": None,
            "wifi_signal_dbm": None,
        }
        counters: dict[str, tuple[int, int]] = {}
        for line in (text or "").splitlines():
            name, separator, data = line.partition(":")
            values = data.split()
            if separator and name.strip() != "lo" and len(values) >= 16:
                try:
                    rx, tx = int(values[0]), int(values[8])
                except ValueError:
                    continue
                if rx >= 0 and tx >= 0:
                    counters[name.strip()] = rx, tx
        if self.previous and counters:
            previous_time, previous = self.previous
            elapsed = now - previous_time
            received = sent = 0.0
            valid = False
            for name, (rx, tx) in counters.items():
                before = previous.get(name)
                if before and elapsed > 0 and rx >= before[0] and tx >= before[1]:
                    received += (rx - before[0]) / elapsed
                    sent += (tx - before[1]) / elapsed
                    valid = True
            if valid:
                result["rx_bytes_s"], result["tx_bytes_s"] = received, sent
        self.previous = (now, counters)
        return result


class CpuFrequencyProvider:
    name = "cpu_frequency"
    timeout_s = 1.0

    def __init__(self, root: Path = Path("/sys/devices/system/cpu")) -> None:
        self.root = root

    def available(self) -> bool:
        return self.root.is_dir()

    def read(self) -> MetricsDict:
        result: MetricsDict = {"max_mhz": None}
        frequencies = []
        for cpu in sorted(self.root.glob("cpu[0-9]*"))[:256]:
            text = read_text(cpu / "cpufreq" / "scaling_cur_freq")
            try:
                mhz = int(text or "") / 1000
            except ValueError:
                continue
            if 0 < mhz < 100000:
                result[f"{cpu.name}_mhz"] = mhz
                frequencies.append(mhz)
        if frequencies:
            result["max_mhz"] = max(frequencies)
        return result

    async def collect(self) -> MetricsDict:
        return await asyncio.to_thread(self.read)
