#!/data/data/com.termux/files/usr/bin/bash
# Foreground only. Does not migrate, create users, change networking or enable runit.
set -euo pipefail
ROOT="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/../.." && pwd)"
cd "$ROOT/backend"
if [[ ! -f .env || ! -x .venv/bin/python ]]; then
  echo "Préparer backend/.env privé et le venv avant de démarrer." >&2; exit 1
fi
if [[ -L .env || "$(stat -c '%a' .env)" != 600 ]]; then
  echo "backend/.env doit être un fichier privé mode 600 (pas un lien)." >&2; exit 1
fi
# Validate effective production settings without printing secrets.
.venv/bin/python - <<'PY'
from app.core.config import settings
if settings.env != 'production' or len(settings.secret_key) < 32:
    raise SystemExit('Configuration production/secret absente ; démarrage refusé.')
PY
exec .venv/bin/python -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --workers 1
