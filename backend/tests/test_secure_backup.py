"""Contrat fournisseur simulé explicite + intégration Restic réel optionnelle (obligatoire CI)."""

import hashlib
import io
import json
import os
import secrets
import shutil
import sqlite3
import stat
import sys
import tarfile
from pathlib import Path

import pytest
from pydantic import ValidationError

from app import secure_backup
from app.core.config import settings
from app.secure_backup import LocalSpec, execute, operate, validate_restore

REAL_RESTIC = shutil.which("restic")

FAKE = r"""
import hashlib,json,os,pathlib,secrets,sys
args=sys.argv[1:]
repo=pathlib.Path(args[args.index('--repo')+1])
password=pathlib.Path(args[args.index('--password-file')+1]).read_bytes().strip()
assert len(password)>=32 and password.decode() not in ' '.join(args)
assert '--no-cache' in args and 'RESTIC_PASSWORD' not in os.environ
operation=next(x for x in args if x in {'init','backup','snapshots','check','restore','ls'})
state_file=repo/'state.json'
if operation=='init':
 state_file.write_text(json.dumps({'password':hashlib.sha256(password).hexdigest(),'rows':[]}))
 print('{}');sys.exit(0)
state=json.loads(state_file.read_text())
if state['password']!=hashlib.sha256(password).hexdigest(): sys.exit(1)
rows=state['rows']
if operation=='snapshots':
 tag=args[args.index('--tag')+1]
 print(json.dumps([row for row in rows if tag in row['tags']]))
elif operation=='ls':
 identifier=args[-1]
 print(json.dumps({'struct_type':'snapshot','id':identifier}))
 print(json.dumps({'struct_type':'node','type':'file','path':'/configdb.tar','size':(repo/(identifier+'.tar')).stat().st_size}))
elif operation=='backup':
 assert '--stdin' in args and args[args.index('--stdin-filename')+1]=='configdb.tar'
 tags=[args[i+1] for i,x in enumerate(args) if x=='--tag']
 content=sys.stdin.buffer.read(); identifier=secrets.token_hex(32)
 (repo/(identifier+'.tar')).write_bytes(content)
 rows.append({'id':identifier,'tags':tags,'digest':hashlib.sha256(content).hexdigest()})
 state_file.write_text(json.dumps(state));print('{}')
elif operation=='restore':
 identifier=args[args.index('restore')+1]
 target=pathlib.Path(args[args.index('--target')+1])
 assert not target.is_symlink(), 'Restic restore requires a directory, not an FD symlink'
 assert args[args.index('--include')+1]=='/configdb.tar'
 (target/'configdb.tar').write_bytes((repo/(identifier+'.tar')).read_bytes())
 (target/'configdb.tar').chmod(0o644)
elif operation=='check':
 assert '--read-data' in args
 for row in rows:
  if hashlib.sha256((repo/(row['id']+'.tar')).read_bytes()).hexdigest()!=row['digest']: sys.exit(1)
 print('{}')
"""


@pytest.fixture
def space(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):  # type: ignore[no-untyped-def]
    folders = {name: tmp_path / name for name in ("repo", "work", "configs", "keys", "db")}
    for folder in folders.values():
        folder.mkdir(mode=0o700)
    password = folders["keys"] / "password"
    password.write_text(secrets.token_urlsafe(48))
    password.chmod(0o600)
    secret = secrets.token_urlsafe(48)
    config = folders["configs"] / ".env"
    config.write_text("PHONENAS_SECRET_KEY=" + secret + "\n")
    config.chmod(0o600)
    database = folders["db"] / "source.db"
    source = sqlite3.connect(database)
    source.execute("PRAGMA journal_mode=WAL")
    source.execute("CREATE TABLE proof (value TEXT)")
    source.execute("INSERT INTO proof VALUES (?)", ("WAL committed",))
    source.commit()
    database.chmod(0o600)
    monkeypatch.setattr(settings, "database_url", f"sqlite+aiosqlite:///{database}")
    monkeypatch.setattr(settings, "nas_roots", {})
    spec = LocalSpec(
        repository=folders["repo"],
        password_file=password,
        workspace=folders["work"],
        config_directory=folders["configs"],
    )
    yield spec, tmp_path, secret, database
    source.close()


@pytest.fixture
def fake(space, monkeypatch: pytest.MonkeyPatch):  # type: ignore[no-untyped-def]
    spec, root, secret, database = space
    executable = root / "restic"
    executable.write_text("#!" + sys.executable + "\n" + FAKE)
    executable.chmod(0o700)
    monkeypatch.setattr(secure_backup.shutil, "which", lambda _: str(executable))
    return spec, root, secret, database


async def test_local_encrypted_backup_workflow_contract_mock_not_crypto_proof(fake) -> None:  # type: ignore[no-untyped-def]
    spec, root, secret, database = fake
    await execute(spec, "init", confirm=True)
    saved = await execute(spec, "backup", confirm=True)
    identifier = str(saved["snapshot"])
    assert len(identifier) == 64 and saved["status"] == "ok"
    await execute(spec, "check", confirm=True)
    destination = root / "restored"
    result = await execute(
        spec, "restore", confirm=True, snapshot=identifier, destination=destination
    )
    assert result["verified"] is True and result["production_replaced"] is False
    assert (destination / "config.env").read_text() == "PHONENAS_SECRET_KEY=" + secret + "\n"
    with sqlite3.connect(destination / "database.sqlite3") as restored:
        assert restored.execute("SELECT value FROM proof").fetchone() == ("WAL committed",)
    assert database.exists()
    assert stat.S_IMODE((destination / "config.env").stat().st_mode) == 0o600
    assert stat.S_IMODE((destination / "configdb.tar").stat().st_mode) == 0o600
    assert not list(spec.workspace.glob("phonenas-config-*"))
    receipts = list(spec.workspace.glob("secure-run-*.json"))
    assert len(receipts) == 8
    for path in receipts:
        assert secret not in path.read_text() and str(spec.password_file) not in path.read_text()
        assert json.loads(path.read_text())["actor"] == f"local-uid:{os.getuid()}"
    with pytest.raises(FileExistsError):
        await execute(spec, "restore", confirm=True, snapshot=identifier, destination=destination)


@pytest.mark.skipif(
    REAL_RESTIC is None, reason="Restic réel absent local : pas de preuve crypto simulée"
)
async def test_real_restic_encryption_integrity_restore(
    space, monkeypatch: pytest.MonkeyPatch
) -> None:  # type: ignore[no-untyped-def]
    spec, root, secret, _database = space
    monkeypatch.setattr(secure_backup.shutil, "which", lambda _: REAL_RESTIC)
    await execute(spec, "init", confirm=True)
    saved = await execute(spec, "backup", confirm=True)
    await execute(spec, "check", confirm=True)
    for path in spec.repository.rglob("*"):
        if path.is_file():
            assert secret.encode() not in path.read_bytes()
    result = await execute(
        spec,
        "restore",
        confirm=True,
        snapshot=str(saved["snapshot"]),
        destination=root / "restored",
    )
    assert result["verified"] is True
    assert (root / "restored" / "config.env").read_text() == "PHONENAS_SECRET_KEY=" + secret + "\n"


@pytest.mark.parametrize(
    "change",
    [
        "missing",
        "password",
        "config-mode",
        "config-link",
        "db-mode",
        "no-config",
        "config-too-large",
    ],
)
async def test_failure_never_reports_success_and_cleans_own_plaintext(
    fake, monkeypatch: pytest.MonkeyPatch, change: str
) -> None:  # type: ignore[no-untyped-def]
    spec, root, _secret, database = fake
    await execute(spec, "init", confirm=True)
    if change == "missing":
        monkeypatch.setattr(secure_backup.shutil, "which", lambda _: None)
    elif change == "password":
        spec.password_file.write_text(secrets.token_urlsafe(48))
    elif change == "config-mode":
        (spec.config_directory / ".env").chmod(0o644)
    elif change == "config-link":
        (spec.config_directory / ".env").rename(root / "retained.env")
        (spec.config_directory / ".env").symlink_to(root / "retained.env")
    elif change == "db-mode":
        database.chmod(0o644)
    elif change == "no-config":
        (spec.config_directory / ".env").unlink()
    else:
        (spec.config_directory / ".env").write_bytes(b"x" * 1048577)
    with pytest.raises((ValueError, OSError)):
        await execute(spec, "backup", confirm=True)
    assert not list(spec.workspace.glob("phonenas-config-*"))
    records = [json.loads(path.read_text()) for path in spec.workspace.glob("*-finished.json")]
    assert records[-1]["status"] in {"ok", "failed_or_unknown"}
    assert any(record["status"] == "failed_or_unknown" for record in records)
    assert database.exists()


async def test_restore_selection_confirmation_and_source_separation(fake) -> None:  # type: ignore[no-untyped-def]
    spec, root, _secret, _database = fake
    with pytest.raises(ValueError):
        await execute(spec, "init", confirm=False)
    assert not list(spec.workspace.iterdir())
    await execute(spec, "init", confirm=True)
    with pytest.raises(ValueError):
        await execute(spec, "init", confirm=True)
    saved = await execute(spec, "backup", confirm=True)
    for destination in [
        spec.config_directory,
        spec.workspace / "output",
        spec.repository / "output",
    ]:
        with pytest.raises(ValueError):
            await operate(
                spec,
                "restore",
                confirm=True,
                snapshot=str(saved["snapshot"]),
                destination=destination,
            )
    with pytest.raises(ValueError):
        await operate(
            spec, "restore", confirm=True, snapshot="f" * 64, destination=root / "not-created"
        )
    assert not (root / "not-created").exists()


def test_overlapping_paths_and_key_in_sources_rejected(space) -> None:  # type: ignore[no-untyped-def]
    spec, _root, _secret, _database = space
    data = spec.model_dump()
    for values in [
        {"workspace": spec.repository / "nested"},
        {"password_file": spec.config_directory / ".env"},
        {"repository": Path("relative")},
    ]:
        with pytest.raises(ValidationError):
            LocalSpec(**{**data, **values})


@pytest.mark.parametrize(
    "name,kind",
    [
        ("../escape", "file"),
        ("unknown", "file"),
        ("config.env", "symlink"),
        ("config.env", "hardlink"),
        ("config.env", "directory"),
    ],
)
def test_malicious_archive_rejected_without_extractall(
    tmp_path: Path, name: str, kind: str
) -> None:
    tmp_path.chmod(0o700)
    archive = tmp_path / "configdb.tar"
    with tarfile.open(archive, "w") as output:
        entry = tarfile.TarInfo(name)
        entry.type = {
            "file": tarfile.REGTYPE,
            "symlink": tarfile.SYMTYPE,
            "hardlink": tarfile.LNKTYPE,
            "directory": tarfile.DIRTYPE,
        }[kind]
        if kind in {"symlink", "hardlink"}:
            entry.linkname = "../outside"
        content = b"untrusted" if kind == "file" else b""
        entry.size = len(content)
        output.addfile(entry, io.BytesIO(content))
    archive.chmod(0o600)
    with pytest.raises(ValueError):
        validate_restore(tmp_path, 1048576)
    assert not (tmp_path.parent / "escape").exists()


async def test_restore_corrupt_archive_never_replaces_production(fake) -> None:  # type: ignore[no-untyped-def]
    spec, root, _secret, database = fake
    await execute(spec, "init", confirm=True)
    saved = await execute(spec, "backup", confirm=True)
    (spec.repository / (str(saved["snapshot"]) + ".tar")).write_bytes(b"corrupt")
    before = hashlib.sha256(database.read_bytes()).hexdigest()
    with pytest.raises(ValueError):
        await execute(spec, "check", confirm=True)
    with pytest.raises((ValueError, tarfile.TarError)):
        await execute(
            spec,
            "restore",
            confirm=True,
            snapshot=str(saved["snapshot"]),
            destination=root / "corrupt-restored",
        )
    assert hashlib.sha256(database.read_bytes()).hexdigest() == before


async def test_application_login_from_restored_sqlite_clone(
    fake, client, monkeypatch: pytest.MonkeyPatch
) -> None:  # type: ignore[no-untyped-def]
    from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

    from app.core import auth

    spec, root, _secret, _database = fake
    application_db = root / "test.db"
    application_db.chmod(0o600)
    monkeypatch.setattr(settings, "database_url", f"sqlite+aiosqlite:///{application_db}")
    await execute(spec, "init", confirm=True)
    saved = await execute(spec, "backup", confirm=True)
    await execute(
        spec,
        "restore",
        confirm=True,
        snapshot=str(saved["snapshot"]),
        destination=root / "restored-app",
    )
    clone = create_async_engine(f"sqlite+aiosqlite:///{root}/restored-app/database.sqlite3")
    factory = async_sessionmaker(clone, expire_on_commit=False)
    monkeypatch.setattr(auth, "Session", factory)
    client.cookies.clear()
    try:
        response = await client.post(
            "/api/v1/auth/login", json={"username": "admin", "password": "a-long-test-password"}
        )
        assert response.status_code == 200
        headers = {"Authorization": "Bearer " + response.json()["access_token"]}
        assert (await client.get("/api/v1/auth/me", headers=headers)).json()["username"] == "admin"
    finally:
        await clone.dispose()
