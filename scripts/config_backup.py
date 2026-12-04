"""Opérations Restic locales explicitement confirmées ; jamais de chemin/secret dans les erreurs."""

import argparse
import asyncio
import json
from pathlib import Path

from app.secure_backup import LocalSpec, execute


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Sauvegarde chiffrée configuration/SQLite PhoneNAS"
    )
    parser.add_argument("operation", choices=["init", "backup", "check", "restore"])
    for name in ["repository", "password-file", "workspace", "config-directory"]:
        parser.add_argument("--" + name, type=Path, required=True)
    parser.add_argument("--snapshot", default="")
    parser.add_argument("--destination", type=Path)
    parser.add_argument("--confirm", action="store_true")
    args = parser.parse_args()
    try:
        spec = LocalSpec(
            repository=args.repository,
            password_file=args.password_file,
            workspace=args.workspace,
            config_directory=args.config_directory,
        )
        result = asyncio.run(
            execute(
                spec,
                args.operation,
                confirm=args.confirm,
                snapshot=args.snapshot,
                destination=args.destination,
            )
        )
    except (Exception, KeyboardInterrupt):  # noqa: BLE001 — frontière CLI expurgée
        # Ne pas afficher str(exc) : les outils/configs peuvent contenir des secrets/chemins.
        print(
            json.dumps(
                {
                    "operation": args.operation,
                    "status": "failed_or_unknown",
                    "instruction": "Inspecter les reçus privés ; aucun retry ou remplacement production automatique.",
                }
            )
        )
        return 1
    print(json.dumps(result))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
