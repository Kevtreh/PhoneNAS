#!/data/data/com.termux/files/usr/bin/bash
# PhoneNAS — installation sur Termux (squelette Phase 0, complété en Phase 1)
#
# Prérequis : Termux + Termux:API, stockage activé (termux-setup-storage),
# wake lock actif. NE RIEN exécuter sans avoir lu docs/FAISABILITE_TERMUX.md.
#
# Ce script installe des paquets (modifie le téléphone) : il demande confirmation.

set -euo pipefail

cat <<'MSG'
=== PhoneNAS — installation Termux ===
Ce script va :
  1. installer les paquets : python python-pip sqlite runit nginx rsync termux-api termux-services
  2. créer le venv ~/phonenas-backend/.venv et y installer les dépendances épinglées
  3. afficher ensuite les étapes MANUELLES (nginx, runit, migrations, wake-lock)

Il ne modifie NI le hotspot existant, NI le routeur MikroTik, NI nginx en production sans vous.
MSG
read -r -p "Continuer ? [oui/NON] " answer
case "${answer,,}" in
  oui|o|yes|y) ;;
  *) echo "Annulé."; exit 0 ;;
esac

pkg update
pkg install -y python python-pip sqlite runit nginx rsync termux-api termux-services

# Le code est transféré par rsync/scp depuis le PC (Phase 1), pas cloné sur le téléphone.
APP_DIR="${PHONENAS_HOME:-$HOME/phonenas-backend}"
if [ -d "$APP_DIR/backend" ]; then
  cd "$APP_DIR/backend"
  python3 -m venv .venv
  . .venv/bin/activate
  pip install --upgrade pip
  pip install .
  # Phase 1 : alembic upgrade head ; ln -s pour chaque service runit ; nginx -s reload
  echo "Venv prêt. Étapes suivantes : voir docs/INSTALLATION_TERMUX.md (livré en Phase 1)."
else
  echo "Code absent dans $APP_DIR — transférer le dépôt d'abord (rsync -av --exclude node_modules . $APP_DIR)." >&2
  exit 1
fi
