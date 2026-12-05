"""Sources Android/Termux : arguments fixes, aucune exécution shell."""

import asyncio
import json
import re
from pathlib import Path
from typing import Protocol

from app.providers.base import MetricsDict
from app.providers.system import read_text


class CommandRunner(Protocol):
    async def __call__(self, *args: str) -> str | None: ...


async def run_command(*args: str) -> str | None:
    """Timeout et récolte du processus même si le provider est annulé."""
    process = await asyncio.create_subprocess_exec(
        *args,
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.DEVNULL,
        limit=65536,
    )
    try:
        async with asyncio.timeout(2):
            output, _ = await process.communicate()
        if len(output) > 65536 or (
            process.returncode != 0
            and not (args[:2] == ("sv", "status") and process.returncode == 1)
        ):
            return None
        return output.decode("utf-8")
    finally:
        if process.returncode is None:
            process.kill()
        await process.wait()


class BatteryProvider:
    name = "battery"
    timeout_s = 3.0

    def __init__(self, runner: CommandRunner = run_command) -> None:
        self.runner = runner

    def available(self) -> bool:
        # La présence du CLI ne prouve pas que l'APK et ses permissions fonctionnent.
        import shutil

        return shutil.which("termux-battery-status") is not None

    async def collect(self) -> MetricsDict:
        result: MetricsDict = dict.fromkeys(
            ["percentage", "temperature", "voltage", "current", "health", "status"]
        )
        try:
            text = await self.runner("termux-battery-status")
            data = json.loads(text or "null")
            if not isinstance(data, dict):
                return result
            for key in result:
                value = data.get(key)
                if key in {"health", "status"}:
                    if isinstance(value, str) and len(value) <= 64:
                        result[key] = value
                elif isinstance(value, (float, int)) and not isinstance(value, bool):
                    result[key] = value
        except (OSError, ValueError, TimeoutError):
            pass
        return result


class ThermalProvider:
    name = "thermal"
    timeout_s = 1.0

    def __init__(self, root: Path = Path("/sys/class/thermal")) -> None:
        self.root = root

    def available(self) -> bool:
        return self.root.is_dir()

    def read(self) -> MetricsDict:
        result: MetricsDict = {"max_celsius": None}
        temperatures = []
        for zone in sorted(self.root.glob("thermal_zone*"))[:64]:
            text = read_text(zone / "temp")
            try:
                value = float(text or "") / 1000
            except ValueError:
                continue
            if -40 <= value <= 150:
                temperatures.append(value)
                result[zone.name + "_celsius"] = value
        if temperatures:
            result["max_celsius"] = max(temperatures)
        return result

    async def collect(self) -> MetricsDict:
        return await asyncio.to_thread(self.read)


class ServiceProvider:
    name = "services"
    timeout_s = 10.0

    def __init__(self, names: tuple[str, ...], runner: CommandRunner = run_command) -> None:
        if (
            len(names) > 8
            or len(set(names)) != len(names)
            or any(not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9-]{0,63}", n) for n in names)
        ):
            raise ValueError("Noms de services invalides ou trop nombreux")
        self.names = names
        self.runner = runner

    def available(self) -> bool:
        import shutil

        return shutil.which("sv") is not None

    async def collect(self) -> MetricsDict:
        result: MetricsDict = {}
        for name in self.names:
            try:
                text = await self.runner("sv", "status", name)
                state, pid, seconds = parse_service(text)
                result[name] = state
                result[f"{name}.pid"] = pid
                result[f"{name}.uptime_s"] = seconds
            except (OSError, TimeoutError):
                result[name] = None
                result[f"{name}.pid"] = None
                result[f"{name}.uptime_s"] = None
        return result


def parse_service(text: str | None) -> tuple[str | None, int | None, int | None]:
    if not text:
        return None, None, None
    # Runit : run: name: (pid 123) 10s ; down: name: 10s, normally up
    match = re.match(r"^(run|down): [^:\n]+: (?:\(pid (\d+)\) )?(\d+)s(?:,|$)", text.strip())
    if not match:
        return None, None, None
    return (
        "up" if match[1] == "run" else "down",
        int(match[2]) if match[2] else None,
        int(match[3]),
    )
