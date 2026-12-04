import json
import stat
import subprocess
import sys
from pathlib import Path


def test_local_prepare_no_secret_output_exclusive_private_file(tmp_path: Path) -> None:
    tmp_path.chmod(0o700)
    script = Path(__file__).resolve().parents[2] / "scripts" / "prepare_totp.py"
    destination = tmp_path / "seed.json"
    args = [sys.executable, str(script), "--user-id", "1", "--output", str(destination)]
    result = subprocess.run(args, capture_output=True, text=True, timeout=10, check=False)  # noqa: S603
    assert result.returncode == 0 and result.stdout == "" and result.stderr == ""
    seed = json.loads(destination.read_text())["1"]
    assert len(seed) == 32 and stat.S_IMODE(destination.stat().st_mode) == 0o600
    repeated = subprocess.run(args, capture_output=True, text=True, timeout=10, check=False)  # noqa: S603
    assert repeated.returncode != 0
    assert seed not in repeated.stdout + repeated.stderr
    assert json.loads(destination.read_text())["1"] == seed
