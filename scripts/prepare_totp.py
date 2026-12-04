"""Prépare un secret local hors API, sans l'imprimer ; n'active aucune politique serveur."""

import argparse
import json
import os
from pathlib import Path

import pyotp


def prepare(destination: Path, user_id: int) -> None:
    if user_id < 1 or not destination.is_absolute():
        raise ValueError("ID positif et chemin absolu hors dépôt requis")
    repository = Path(__file__).resolve().parents[1]
    parent = destination.parent.resolve(strict=True)
    if parent == repository or repository in parent.parents:
        raise ValueError("Destination hors dépôt requise")
    info = parent.stat()
    if info.st_uid != os.getuid() or info.st_mode & 0o077:
        raise ValueError("Dossier privé 0700 requis")
    # Le parent doit rester sous contrôle exclusif de l'opérateur local ; aucun écrasement.
    opened = os.open(
        str(parent / destination.name),
        os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW,
        0o600,
    )
    try:
        data = json.dumps({str(user_id): pyotp.random_base32()}).encode()
        with os.fdopen(opened, "wb", closefd=False) as output:
            output.write(data)
            output.flush()
            os.fsync(opened)
    finally:
        os.close(opened)


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Préparer un fichier TOTP local privé sans sortie secrète"
    )
    parser.add_argument("--user-id", type=int, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    prepare(args.output, args.user_id)


if __name__ == "__main__":
    main()
