#!/data/data/com.termux/files/usr/bin/bash
# Explicit preparation only. Never enables services, migrates a DB or changes the network.
set -euo pipefail
ROOT="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/../.." && pwd)"
APP_DIR="${PHONENAS_HOME:-$ROOT}"
if [[ "${PREFIX:-}" != /data/data/com.termux/files/usr ]]; then
  echo "Refus : ce script est réservé à Termux (pas au PC)." >&2; exit 1
fi
if [[ ! -f "$APP_DIR/backend/pyproject.toml" || ! -f "$APP_DIR/frontend/index.html" || ! -f "$APP_DIR/RELEASE.json" ]]; then
  echo "Paquet connecté incomplet : construire et transférer une release vérifiée." >&2; exit 1
fi
command -v python >/dev/null || { echo "Python requis pour vérifier le paquet ; installer python manuellement avec accord." >&2; exit 1; }
python "$APP_DIR/scripts/verify_phone_release.py" "$APP_DIR"
if [[ -e "$APP_DIR/backend/.venv" ]]; then
  echo "Venv existant : utiliser un nouveau répertoire de release, sans écrasement." >&2; exit 1
fi
cat <<'MSG'
Préparation PhoneNAS connecté : installe python/python-pip/sqlite/nginx/rsync/termux-api,
puis les dépendances Python dans le venv privé de cette release.
Aucun service permanent, migration, bootstrap, paquet termux-services, wake-lock,
configuration nginx, hotspot, routeur, firewall ou port LAN ne sera activé.
Les dépendances natives Android restent à valider. Lire la procédure de déploiement.
MSG
read -r -p "Autoriser ces installations de paquets et ce venv ? [oui/NON] " answer
[[ "$answer" == oui ]] || { echo "Annulé."; exit 0; }
pkg install -y python python-pip sqlite nginx rsync termux-api
cd "$APP_DIR/backend"
python -m venv .venv
.venv/bin/python -m pip install --require-hashes -r requirements.lock
.venv/bin/python -m pip install --no-deps --no-build-isolation .
echo "Dépendances préparées. Config, migration, compte admin, TLS et démarrage restent MANUELS."
