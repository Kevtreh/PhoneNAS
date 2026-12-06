"""Assemble a connected-only, secret-free source release. No phone/network side effects."""

import argparse
import gzip
import hashlib
import io
import json
import re
import subprocess
import tarfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DOCS = (
    "INSTALLATION_TELEPHONE_CONNECTE.md",
    "FAISABILITE_TERMUX.md",
    "SECURITE_PHASE4.md",
    "ADMINISTRATION_SERVICES.md",
    "NAS_PROTOCOLS_BACKUPS.md",
)


def read_source(root: Path, path: Path) -> bytes:
    relative = path.relative_to(root)
    if any(
        (root / Path(*relative.parts[:n])).is_symlink()
        for n in range(1, len(relative.parts) + 1)
    ):
        raise ValueError("Symlink forbidden in release inputs")
    return path.read_bytes()


def frontend_fingerprint(root: Path) -> str:
    base = root / "frontend"
    paths = [
        p
        for folder in ("src", "scripts")
        for p in (base / folder).rglob("*")
        if p.is_file()
    ]
    paths += [
        p
        for p in base.iterdir()
        if p.is_file()
        and re.fullmatch(r"index\.html|package(-lock)?\.json|.*config\..*", p.name)
    ]
    digest = hashlib.sha256()
    for path in sorted(paths, key=lambda p: p.relative_to(base).as_posix()):
        digest.update(path.relative_to(base).as_posix().encode() + b"\0")
        digest.update(read_source(root, path) + b"\0")
    return digest.hexdigest()


def collect(root: Path) -> dict[str, bytes]:
    files: dict[str, bytes] = {}
    for source, destination in (
        ("backend/app", "backend/app"),
        ("backend/migrations", "backend/migrations"),
    ):
        for path in sorted((root / source).rglob("*")):
            if path.suffix == ".py" or path.name == "script.py.mako":
                relative = path.relative_to(root / source)
                files[f"{destination}/{relative.as_posix()}"] = read_source(root, path)
    if not files or "backend/app/main.py" not in files:
        raise ValueError("Backend source missing")
    for name in ("pyproject.toml", "alembic.ini", "requirements.lock"):
        files[f"backend/{name}"] = read_source(root, root / "backend" / name)
    dist = root / "frontend/dist-phone"
    proof = read_source(root, dist / ".vite/source.sha256").decode().strip()
    if proof != frontend_fingerprint(root):
        raise ValueError("Stale frontend build: run npm run build:phone again")
    manifest = json.loads(read_source(root, dist / ".vite/manifest.json"))
    entries = [row for row in manifest.values() if row.get("isEntry")]
    if len(entries) != 1 or entries[0].get("src") != "index.html":
        raise ValueError("Expected one connected index.html entry")
    for path in sorted(dist.rglob("*")):
        if not path.is_file():
            continue
        relative = path.relative_to(dist)
        if relative.parts[0] == ".vite":
            continue
        name = relative.as_posix()
        # No public-directory files, SW, maps, preview entry or extra generated scripts.
        if name != "index.html" and not re.fullmatch(
            r"assets/[A-Za-z0-9_-]+\.(?:js|css)", name
        ):
            raise ValueError("Unexpected frontend artifact")
        data = read_source(root, path)
        if any(
            marker in data
            for marker in (
                b"demo-app",
                b"synthetic-only",
                b"preview.html",
                b"serviceWorker.register",
                b"Paysage-demo",
            )
        ):
            raise ValueError("Demo marker found in phone assets")
        files[f"frontend/{name}"] = data
    if "frontend/index.html" not in files:
        raise ValueError("Connected frontend missing")
    for relative in (
        "deploy/termux/install.sh",
        "deploy/termux/start-api.sh",
        "deploy/nginx/phonenas-phone.conf",
        "scripts/verify_phone_release.py",
        "deploy/termux/production.env.example",
    ):
        files[relative] = read_source(root, root / relative)
    for name in DOCS:
        files[f"docs/{name}"] = read_source(root, root / "docs" / name)
    return files


def build(root: Path, output: Path, revision: str, dirty: bool = False) -> Path:
    if not re.fullmatch(r"[0-9a-f]{40}", revision):
        raise ValueError("Expected full Git revision")
    files = collect(root)
    manifest = {
        "format": 1,
        "revision": revision,
        "product": "connected-phone",
        "phoneValidated": False,
        "workingTreeSnapshot": dirty,
        "files": {
            name: hashlib.sha256(data).hexdigest()
            for name, data in sorted(files.items())
        },
    }
    files["RELEASE.json"] = (
        json.dumps(manifest, indent=2, sort_keys=True) + "\n"
    ).encode()
    output.mkdir(parents=True, exist_ok=True)
    suffix = "-working-tree" if dirty else ""
    archive = output / f"phonenas-phone-{revision[:12]}{suffix}.tar.gz"
    # Exclusive creation: never overwrite a previous release.
    with (
        archive.open("xb") as target,
        gzip.GzipFile(fileobj=target, mode="wb", filename="", mtime=0) as compressed,
        tarfile.open(fileobj=compressed, mode="w|") as tar,
    ):
        for name, data in sorted(files.items()):
            info = tarfile.TarInfo(f"phonenas-phone-{revision[:12]}/{name}")
            info.size = len(data)
            info.mode = 0o755 if name.endswith(".sh") else 0o644
            tar.addfile(info, io.BytesIO(data))
    digest = hashlib.sha256(archive.read_bytes()).hexdigest()
    archive.with_suffix(archive.suffix + ".sha256").write_text(
        f"{digest}  {archive.name}\n"
    )
    return archive


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=ROOT / "releases")
    parser.add_argument(
        "--working-tree",
        action="store_true",
        help="Explicitly label an uncommitted snapshot; never claim the base revision contains these files",
    )
    args = parser.parse_args()
    dirty = bool(
        subprocess.check_output(["git", "status", "--porcelain"], cwd=ROOT).strip()
    )
    if dirty and not args.working_tree:
        raise SystemExit("Commit changes before building a traceable release")
    revision = subprocess.check_output(
        ["git", "rev-parse", "HEAD"], cwd=ROOT, text=True
    ).strip()
    print(build(ROOT, args.output, revision, dirty=dirty))


if __name__ == "__main__":
    main()
