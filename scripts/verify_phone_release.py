"""Verify release contents and SHA-256 hashes, without extraction, imports or network."""

import argparse
import hashlib
import json
import re
import tarfile
from pathlib import Path, PurePosixPath

MAX_BYTES = 64 * 1024 * 1024


def allowed(name: str) -> bool:
    parts = PurePosixPath(name).parts
    if not parts or ".." in parts or "\\" in name or name.startswith("/"):
        return False
    return bool(
        re.fullmatch(r"backend/(?:app|migrations)/[A-Za-z0-9_/]+\.py", name)
        or name
        in {
            "backend/migrations/script.py.mako",
            "backend/requirements.lock",
            "backend/pyproject.toml",
            "backend/alembic.ini",
        }
        or re.fullmatch(r"frontend/assets/[A-Za-z0-9_-]+\.(?:js|css)", name)
        or name == "frontend/index.html"
        or name
        in {
            "deploy/termux/install.sh",
            "deploy/termux/start-api.sh",
            "deploy/termux/production.env.example",
            "deploy/nginx/phonenas-phone.conf",
            "scripts/verify_phone_release.py",
        }
        or re.fullmatch(r"docs/[A-Z0-9_]+\.md", name)
    )


def verify_files(files: dict[str, bytes]) -> dict[str, object]:
    raw = files.get("RELEASE.json", b"")
    if len(raw) > 1024 * 1024:
        raise ValueError("Manifest too large")
    manifest = json.loads(raw)
    if (
        manifest.get("format") != 1
        or manifest.get("product") != "connected-phone"
        or not re.fullmatch(r"[0-9a-f]{40}", manifest.get("revision", ""))
    ):
        raise ValueError("Invalid release manifest")
    expected = manifest.get("files")
    if not isinstance(expected, dict) or set(files) != set(expected) | {"RELEASE.json"}:
        raise ValueError("Missing or unexpected release file")
    for name, digest in expected.items():
        if not allowed(name) or hashlib.sha256(files[name]).hexdigest() != digest:
            raise ValueError("Forbidden path or integrity mismatch")
    if not {
        "frontend/index.html",
        "backend/app/main.py",
        "backend/alembic.ini",
    }.issubset(expected):
        raise ValueError("Connected application incomplete")
    for name, data in files.items():
        if name.startswith("frontend/") and any(
            marker in data
            for marker in (
                b"demo-app",
                b"synthetic-only",
                b"preview.html",
                b"serviceWorker.register",
                b"Paysage-demo",
            )
        ):
            raise ValueError("Demo or service worker found in phone build")
    return manifest


def verify(path: Path) -> dict[str, object]:
    files: dict[str, bytes] = {}
    size = 0
    if path.is_dir():
        for entry in path.rglob("*"):
            if entry.is_symlink():
                raise ValueError("Symlink forbidden")
            if entry.is_file():
                size += entry.stat().st_size
                if size > MAX_BYTES:
                    raise ValueError("Release too large")
                files[entry.relative_to(path).as_posix()] = entry.read_bytes()
    else:
        prefix = None
        with tarfile.open(path, "r:gz") as archive:
            for member in archive:
                parts = PurePosixPath(member.name).parts
                if (
                    not member.isfile()
                    or len(parts) < 2
                    or ".." in parts
                    or member.name.startswith("/")
                ):
                    raise ValueError("Unsafe archive entry")
                if prefix is None:
                    prefix = parts[0]
                if parts[0] != prefix:
                    raise ValueError("Multiple archive roots")
                name = "/".join(parts[1:])
                if name in files:
                    raise ValueError("Duplicate archive entry")
                size += member.size
                if size > MAX_BYTES:
                    raise ValueError("Release too large")
                source = archive.extractfile(member)
                if source is None:
                    raise ValueError("Missing archive data")
                files[name] = source.read()
    return verify_files(files)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("path", type=Path)
    args = parser.parse_args()
    try:
        manifest = verify(args.path)
    except (ValueError, OSError, tarfile.TarError, TypeError, AttributeError):
        raise SystemExit(
            "Release verification FAILED (no contents displayed)"
        ) from None
    print(f"Connected-only release verified: {manifest['revision']}")
    print("Integrity only, not publisher authentication or Android certification.")


if __name__ == "__main__":
    main()
