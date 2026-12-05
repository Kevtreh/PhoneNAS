"""FR-F09 : administration locale Restic, jamais de restauration en place ni de secret en argv."""

import asyncio
import fcntl
import hashlib
import json
import os
import re
import secrets
import shutil
import sqlite3
import stat
import tarfile
import tempfile
import time
from contextlib import closing, suppress
from datetime import UTC, datetime
from pathlib import Path
from typing import Literal
from urllib.parse import quote

from pydantic import BaseModel, ConfigDict, Field, model_validator
from sqlalchemy.engine import make_url

from app import backup_fs, nas_fs, sqlite_backup
from app.core.config import settings

TAG = "phonenas-configdb"
ARCHIVE = "configdb.tar"
FILES = {"database.sqlite3", "config.env", "config.toml", "manifest.json"}
MAXIMUM = 67108864
CHECKOUT = Path(__file__).resolve().parents[2]


class LocalSpec(BaseModel):
    model_config = ConfigDict(extra="forbid", hide_input_in_errors=True)
    repository: Path = Field(repr=False)
    password_file: Path = Field(repr=False)
    workspace: Path = Field(repr=False)
    config_directory: Path = Field(repr=False)
    max_bytes: int = Field(default=MAXIMUM, ge=1048576, le=MAXIMUM)

    @model_validator(mode="after")
    def separate(self) -> "LocalSpec":
        paths = [self.repository, self.workspace, self.config_directory]
        checkout = CHECKOUT
        for index, path in enumerate(paths):
            if not path.is_absolute() or ".." in path.parts:
                raise ValueError("Répertoires absolus requis")
            if index < 2 and (
                path == checkout or checkout in path.parents or path in checkout.parents
            ):
                raise ValueError("Artefacts hors dépôt requis")
            for other in paths[:index]:
                if path == other or path in other.parents or other in path.parents:
                    raise ValueError("Répertoires distincts sans chevauchement requis")
            for root in settings.nas_roots.values():
                other = Path(root)
                if path == other or path in other.parents or other in path.parents:
                    raise ValueError("Séparer des données NAS")
        if (
            not self.password_file.is_absolute()
            or ".." in self.password_file.parts
            or any(
                self.password_file == path or path in self.password_file.parents for path in paths
            )
        ):
            raise ValueError("Mot de passe séparé des sources/artefacts requis")
        for protected_root in [checkout, *[Path(value) for value in settings.nas_roots.values()]]:
            if self.password_file == protected_root or protected_root in self.password_file.parents:
                raise ValueError("Mot de passe hors dépôt et hors NAS requis")
        return self


def private_file(parent: int, name: str, cap: int) -> int:
    opened = os.open(
        name, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK | os.O_CLOEXEC, dir_fd=parent
    )
    try:
        info = os.fstat(opened)
        if (
            not stat.S_ISREG(info.st_mode)
            or info.st_nlink != 1
            or info.st_uid != os.getuid()
            or info.st_mode & 0o077
            or info.st_size > cap
        ):
            raise ValueError("Fichier privé ordinaire borné requis")
        return opened
    except BaseException:
        os.close(opened)
        raise


def file_digest(path: Path, cap: int) -> tuple[int, str]:
    with backup_fs.store(str(path.parent)) as parent:
        opened = private_file(parent, path.name, cap)
        try:
            before = os.fstat(opened)
            digest = hashlib.sha256()
            total = 0
            while block := os.read(opened, 65536):
                total += len(block)
                if total > cap:
                    raise ValueError("Taille dépassée")
                digest.update(block)
            after = os.fstat(opened)
            if (before.st_size, before.st_mtime_ns, before.st_ctime_ns) != (
                after.st_size,
                after.st_mtime_ns,
                after.st_ctime_ns,
            ):
                raise ValueError("Fichier instable")
            return total, digest.hexdigest()
        finally:
            os.close(opened)


async def command(
    spec: LocalSpec, args: list[str], stdin: int | None = None, *, extra_fds: tuple[int, ...] = ()
) -> bytes:
    executable = shutil.which("restic")
    if not executable:
        raise ValueError("Restic absent")
    # Chemins ouverts sans suivre les liens ; descripteurs conservés jusqu'à fin de l'enfant.
    with (
        backup_fs.store(str(spec.repository)) as repo,
        backup_fs.store(str(spec.password_file.parent)) as passwords,
    ):
        password = private_file(passwords, spec.password_file.name, 4096)
        try:
            value = os.pread(password, 4097, 0).strip()
            if len(value) < 32 or b"\x00" in value:
                raise ValueError("Mot de passe aléatoire d'au moins32octets requis")
            process = await asyncio.create_subprocess_exec(
                executable,
                "--repo",
                f"/proc/self/fd/{repo}",
                "--password-file",
                f"/proc/self/fd/{password}",
                "--no-cache",
                *args,
                pass_fds=(repo, password, *extra_fds),
                stdin=stdin if stdin is not None else asyncio.subprocess.DEVNULL,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.DEVNULL,
                env={
                    "PATH": str(Path(executable).parent),
                    "LANG": "C",
                    "TMPDIR": str(spec.workspace),
                },
            )
            try:
                data = bytearray()
                assert process.stdout is not None
                async with asyncio.timeout(120):
                    while chunk := await process.stdout.read(65536):
                        data.extend(chunk)
                        if len(data) > 1048576:
                            raise ValueError("Sortie fournisseur trop grande")
                    code = await process.wait()
                if code:
                    raise ValueError("Restic échoué, résultat non validé")
                return bytes(data)
            finally:
                if process.returncode is None:
                    process.kill()
                    waiter = asyncio.create_task(process.wait())
                    while not waiter.done():
                        with suppress(asyncio.CancelledError):
                            await asyncio.shield(waiter)
                    waiter.result()
        finally:
            os.close(password)


async def snapshots(spec: LocalSpec, tag: str = TAG) -> list[dict[str, object]]:
    value = json.loads(await command(spec, ["snapshots", "--json", "--tag", tag]))
    if not isinstance(value, list) or len(value) > 32:
        raise ValueError("Inventaire snapshots non admissible")
    rows: list[dict[str, object]] = []
    for row in value:
        if (
            not isinstance(row, dict)
            or not isinstance(row.get("id"), str)
            or not re.fullmatch(r"[a-f0-9]{64}", row["id"])
        ):
            raise ValueError("Snapshot non admissible")
        rows.append(row)
    return rows


def copy_config(source: int, name: str, destination: Path, cap: int) -> int:
    opened = private_file(source, name, cap)
    try:
        before = os.fstat(opened)
        total = 0
        with destination.open("xb") as output:
            os.chmod(destination, 0o600)
            while block := os.read(opened, 65536):
                total += len(block)
                if total > cap:
                    raise ValueError("Configuration trop grande")
                output.write(block)
            output.flush()
            os.fsync(output.fileno())
        after = os.fstat(opened)
        if (before.st_size, before.st_mtime_ns, before.st_ctime_ns) != (
            after.st_size,
            after.st_mtime_ns,
            after.st_ctime_ns,
        ):
            raise ValueError("Configuration instable")
        return total
    finally:
        os.close(opened)


def pack(stage: Path, cap: int) -> Path:
    manifest: dict[str, object] = {"format": 1, "files": {}}
    entries: dict[str, dict[str, object]] = {}
    total = 0
    for path in sorted(stage.iterdir()):
        if path.name not in FILES - {"manifest.json"}:
            raise ValueError("Source inattendue")
        size, digest = file_digest(path, cap)
        total += size
        if total > cap - 65536:
            raise ValueError("Archive trop grande")
        entries[path.name] = {"bytes": size, "sha256": digest}
    manifest["files"] = entries
    metadata = stage / "manifest.json"
    with metadata.open("x") as output:
        os.chmod(metadata, 0o600)
        json.dump(manifest, output, sort_keys=True)
    archive = stage / ARCHIVE
    with archive.open("xb") as output:
        os.chmod(archive, 0o600)
        with tarfile.open(fileobj=output, mode="w", format=tarfile.USTAR_FORMAT) as tar:
            for name in sorted([*entries, "manifest.json"]):
                tar.add(stage / name, arcname=name, recursive=False)
        output.flush()
        os.fsync(output.fileno())
    if archive.stat().st_size > cap:
        raise ValueError("Archive trop grande")
    return archive


async def build_archive(spec: LocalSpec, stage: Path) -> Path:
    url = make_url(settings.database_url)
    if url.drivername != "sqlite+aiosqlite" or not url.database or url.database == ":memory:":
        raise ValueError("SQLite locale requise")
    source = await asyncio.to_thread(Path(url.database).absolute)
    with backup_fs.store(str(source.parent)) as parent:
        opened = private_file(parent, source.name, spec.max_bytes)
        try:
            before = os.fstat(opened)
            receipt = await sqlite_backup.snapshot(
                str(source), str(stage), spec.max_bytes - 65536, 1
            )
            current = os.stat(source, follow_symlinks=False)
            if (before.st_dev, before.st_ino) != (current.st_dev, current.st_ino):
                raise ValueError("Source DB remplacée")
            (stage / receipt.name).rename(stage / "database.sqlite3")
        finally:
            os.close(opened)
    copied = 0
    with backup_fs.store(str(spec.config_directory)) as configs:
        for name, output in [(".env", "config.env"), ("config.toml", "config.toml")]:
            try:
                copied += copy_config(configs, name, stage / output, 1048576)
            except FileNotFoundError:
                continue
    if copied == 0:
        raise ValueError("Configuration absente")
    return pack(stage, spec.max_bytes)


def validate_restore(destination: Path, cap: int) -> None:
    archive = destination / ARCHIVE
    with backup_fs.store(str(destination)) as parent:
        opened = nas_fs.regular(parent, ARCHIVE)
        try:
            if os.fstat(opened).st_uid != os.getuid():
                raise ValueError("Propriétaire restauration invalide")
            os.fchmod(opened, 0o600)
        finally:
            os.close(opened)
    file_digest(archive, cap)
    found: set[str] = set()
    total = 0
    with tarfile.open(archive, mode="r:") as tar:
        for member in tar:
            if (
                member.name not in FILES
                or member.name in found
                or not member.isfile()
                or member.linkname
                or member.sparse is not None
                or member.size < 0
            ):
                raise ValueError("Entrée archive refusée")
            total += member.size
            if total > cap or len(found) >= 4:
                raise ValueError("Archive hors limite")
            found.add(member.name)
            content = tar.extractfile(member)
            if content is None:
                raise ValueError("Fichier archive absent")
            with content, (destination / member.name).open("xb") as output:
                os.chmod(destination / member.name, 0o600)
                remaining = member.size
                while remaining:
                    block = content.read(min(65536, remaining))
                    if not block:
                        raise ValueError("Archive tronquée")
                    output.write(block)
                    remaining -= len(block)
                output.flush()
                os.fsync(output.fileno())
    if not {"database.sqlite3", "manifest.json"} <= found or not found & {
        "config.env",
        "config.toml",
    }:
        raise ValueError("Archive incomplète")
    manifest_file = destination / "manifest.json"
    if manifest_file.stat().st_size > 4096:
        raise ValueError("Manifeste trop grand")
    manifest = json.loads(manifest_file.read_bytes())
    if (
        not isinstance(manifest, dict)
        or manifest.get("format") != 1
        or not isinstance(manifest.get("files"), dict)
    ):
        raise ValueError("Manifeste invalide")
    entries = manifest["files"]
    if set(entries) != found - {"manifest.json"}:
        raise ValueError("Inventaire incohérent")
    for name, expected in entries.items():
        size, digest = file_digest(destination / name, cap)
        if (
            not isinstance(expected, dict)
            or expected.get("bytes") != size
            or expected.get("sha256") != digest
        ):
            raise ValueError("Empreinte refusée")
    deadline = time.monotonic() + 15
    with closing(
        sqlite3.connect(
            "file:" + quote(str(destination / "database.sqlite3"), safe="/") + "?mode=ro",
            uri=True,
            timeout=2,
        )
    ) as db:
        db.execute("PRAGMA trusted_schema=OFF")
        db.set_progress_handler(lambda: int(time.monotonic() > deadline), 1000)
        if db.execute("PRAGMA quick_check").fetchone() != ("ok",):
            raise ValueError("Intégrité SQLite refusée")
    with backup_fs.store(str(destination)) as folder:
        os.fsync(folder)


async def operate(
    spec: LocalSpec,
    operation: Literal["init", "backup", "check", "restore"],
    *,
    confirm: bool,
    snapshot: str = "",
    destination: Path | None = None,
) -> dict[str, object]:
    if not confirm or operation not in {"init", "backup", "check", "restore"}:
        raise ValueError("Opération nommée et confirmation requises")
    # Vérifier même pour check/init : pas de workspace/source implicitement créé.
    with backup_fs.store(str(spec.workspace)), backup_fs.store(str(spec.config_directory)):
        pass
    if operation == "init":
        with backup_fs.store(str(spec.repository)) as repo, os.scandir(repo) as entries:
            if next(entries, None) is not None:
                raise ValueError("Dépôt vide requis pour init")
        await command(spec, ["init", "--json"])
        return {"operation": operation, "status": "ok"}
    if operation == "check":
        await command(spec, ["check", "--read-data"])
        return {"operation": operation, "status": "ok"}
    rows = await snapshots(spec)
    if operation == "backup":
        with (
            backup_fs.store(str(spec.workspace)) as work,
            backup_fs.store(str(spec.repository)) as repo,
        ):
            work_space, repo_space = os.fstatvfs(work), os.fstatvfs(repo)
            shared_device = os.fstat(work).st_dev == os.fstat(repo).st_dev
            needed = (3 if shared_device else 2) * spec.max_bytes + 33554432
            if (
                work_space.f_bavail * work_space.f_frsize < needed
                or repo_space.f_bavail * repo_space.f_frsize < spec.max_bytes + 16777216
            ):
                raise ValueError("Espace de sécurité insuffisant")
        if len(rows) >= 16:
            raise ValueError("Maximum16 snapshots, rétention manuelle requise")
        # Le nettoyage ne vise que notre propre dossier temporaire généré, jamais les sources.
        with tempfile.TemporaryDirectory(
            prefix="phonenas-config-", dir=spec.workspace
        ) as directory:
            stage = Path(directory)
            archive = await build_archive(spec, stage)
            run_tag = "run-" + secrets.token_hex(16)
            with archive.open("rb") as incoming:
                await command(
                    spec,
                    [
                        "backup",
                        "--json",
                        "--stdin",
                        "--stdin-filename",
                        ARCHIVE,
                        "--tag",
                        TAG,
                        "--tag",
                        run_tag,
                    ],
                    stdin=incoming.fileno(),
                )
            saved = await snapshots(spec, run_tag)
            if len(saved) != 1:
                raise ValueError("Résultat de sauvegarde inconnu")
            return {"operation": operation, "status": "ok", "snapshot": saved[0]["id"]}
    if not re.fullmatch(r"[a-f0-9]{64}", snapshot) or not any(
        row["id"] == snapshot for row in rows
    ):
        raise ValueError("Snapshot absent ou non autorisé")
    archive_size = await inspect_snapshot(spec, snapshot)
    if destination is None or not destination.is_absolute() or ".." in destination.parts:
        raise ValueError("Nouvelle destination absolue requise")
    # Aucune restauration dans les sources, le dépôt, NAS ou workspace.
    for other in [
        spec.repository,
        spec.workspace,
        spec.config_directory,
        CHECKOUT,
        *[Path(root) for root in settings.nas_roots.values()],
    ]:
        if destination == other or destination in other.parents or other in destination.parents:
            raise ValueError("Destination chevauchante")
    with backup_fs.store(str(destination.parent)) as parent:
        space = os.fstatvfs(parent)
        if space.f_bavail * space.f_frsize < 2 * archive_size + 16777216:
            raise ValueError("Espace restauration insuffisant")
        os.mkdir(destination.name, mode=0o700, dir_fd=parent)  # Exclusif : aucun écrasement.
        restored = os.open(destination.name, nas_fs.DIRECTORY, dir_fd=parent)
        try:
            await command(
                spec,
                [
                    "restore",
                    snapshot,
                    "--target",
                    f"/proc/self/fd/{parent}/{destination.name}",
                    "--include",
                    f"/{ARCHIVE}",
                ],
                extra_fds=(parent,),
            )
            os.fchmod(restored, 0o700)
            validate_restore(destination, spec.max_bytes)
            os.fsync(restored)
            os.fsync(parent)
        finally:
            os.close(restored)
    return {
        "operation": operation,
        "status": "ok",
        "snapshot": snapshot,
        "verified": True,
        "production_replaced": False,
    }


def receipt(operation: str, status: str) -> dict[str, object]:
    return {
        "operation": operation,
        "status": status,
        "timestamp": datetime.now(UTC).isoformat(),
        "actor": f"local-uid:{os.getuid()}",
        "ip": None,
    }


def save_receipt(workspace: Path, name: str, data: dict[str, object]) -> None:
    with backup_fs.store(str(workspace)) as parent:
        opened = os.open(
            name, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600, dir_fd=parent
        )
        try:
            with os.fdopen(opened, "wb", closefd=False) as output:
                output.write(json.dumps(data, sort_keys=True).encode())
                output.flush()
                os.fsync(opened)
            os.fsync(parent)
        finally:
            os.close(opened)


async def _execute_locked(
    spec: LocalSpec,
    operation: Literal["init", "backup", "check", "restore"],
    *,
    confirm: bool,
    snapshot: str = "",
    destination: Path | None = None,
) -> dict[str, object]:
    if not confirm or operation not in {"init", "backup", "check", "restore"}:
        raise ValueError("Opération nommée et confirmation requises")
    with backup_fs.store(str(spec.workspace)) as parent, os.scandir(parent) as entries:
        for count, _entry in enumerate(entries, 1):
            if count >= 256:
                raise ValueError("Workspace plein : inspection/rétention manuelle requise")
    run_id = secrets.token_hex(16)
    prefix = "secure-run-" + run_id
    requested = receipt(operation, "requested")
    requested["run_id"] = run_id
    save_receipt(spec.workspace, prefix + "-requested.json", requested)
    try:
        result = await operate(
            spec, operation, confirm=True, snapshot=snapshot, destination=destination
        )
    except BaseException:
        save_receipt(
            spec.workspace,
            prefix + "-finished.json",
            {**receipt(operation, "failed_or_unknown"), "run_id": run_id},
        )
        raise
    final = {**receipt(operation, "ok"), **result, "run_id": run_id}
    save_receipt(spec.workspace, prefix + "-finished.json", final)
    return final


async def inspect_snapshot(spec: LocalSpec, snapshot: str) -> int:
    data = await command(spec, ["ls", "--json", snapshot])
    size: int | None = None
    for line in data.splitlines():
        row = json.loads(line)
        if not isinstance(row, dict):
            raise ValueError("Inventaire fichier invalide")
        if row.get("struct_type") == "snapshot":
            continue
        if row.get("type") == "dir" and row.get("path") == "/":
            continue
        value = row.get("size")
        if (
            size is not None
            or row.get("type") != "file"
            or row.get("path") != "/" + ARCHIVE
            or type(value) is not int
            or not 0 <= value <= spec.max_bytes
        ):
            raise ValueError("Contenu snapshot hors périmètre")
        size = value
    if size is None:
        raise ValueError("Archive absente du snapshot")
    return size


async def execute(
    spec: LocalSpec,
    operation: Literal["init", "backup", "check", "restore"],
    *,
    confirm: bool,
    snapshot: str = "",
    destination: Path | None = None,
) -> dict[str, object]:
    # Verrou local de cet outil ; les autres clients Restic restent hors de ce verrou.
    with backup_fs.store(str(spec.repository)) as repo:
        try:
            fcntl.flock(repo, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            raise ValueError("Opération locale déjà en cours") from None
        return await _execute_locked(
            spec, operation, confirm=confirm, snapshot=snapshot, destination=destination
        )
