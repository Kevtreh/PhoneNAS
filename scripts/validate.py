"""Validation PC + Pixel simulé ; aucun téléphone, réseau distant ni base existante."""

import os
import subprocess
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BACKEND = ROOT / "backend"
BIN = BACKEND / ".venv" / "bin"


def run(args: list[str], cwd: Path, env: dict[str, str] | None = None) -> None:
    print(f"\n>>> {' '.join(args)}", flush=True)
    subprocess.run(args, cwd=cwd, env=env, check=True)


def main() -> None:
    run([str(BIN / "ruff"), "check", "."], BACKEND)
    run([str(BIN / "ruff"), "format", "--check", "."], BACKEND)
    run([str(BIN / "mypy")], BACKEND)
    run([str(BIN / "pytest"), "--cov=app", "--cov-fail-under=70"], BACKEND)
    with tempfile.TemporaryDirectory(prefix="phonenas-validation-") as directory:
        env = os.environ.copy()
        env["PHONENAS_DATABASE_URL"] = f"sqlite+aiosqlite:///{directory}/validation.db"
        run([str(BIN / "alembic"), "upgrade", "head"], BACKEND, env)
        run([str(BIN / "alembic"), "check"], BACKEND, env)
    for task in ("lint", "typecheck", "format:check", "test", "build", "build:preview"):
        run(["npm", "run", task], ROOT / "frontend")
    print("\nPC ET MOCK : OK. Matériel Pixel, APK, egress Telegram et performance NON validés.")


if __name__ == "__main__":
    main()
