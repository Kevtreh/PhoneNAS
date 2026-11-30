#!/data/data/com.termux/files/usr/bin/bash
# PhoneNAS — vérification de faisabilité Termux (Phase 0, jalon J1)
#
# À lancer SUR LE TÉLÉPHONE (Pixel 2 XL, pas de root requis) :
#   bash deploy/termux/check-termux.sh
#
# Options :
#   --skip-pip     ne pas créer le venv jetable ni installer les dépendances
#   --keep-venv    conserver le venv de vérification (par défaut : supprimé en cas de succès)
#
# Le script n'écrit rien hors de ~/phonenas-feasibility-* (venv jetable).
# Il n'installe AUCUN paquet système : il ne fait que lire des capteurs et
# tenter un pip install dans un venv temporaire.

set -u

SKIP_PIP=0
KEEP_VENV=0
for arg in "$@"; do
  case "$arg" in
    --skip-pip)  SKIP_PIP=1 ;;
    --keep-venv) KEEP_VENV=1 ;;
    -h|--help)   grep '^#' "$0" | sed 's/^# \{0,1\}//' ; exit 0 ;;
    *) echo "Option inconnue : $arg" >&2 ; exit 2 ;;
  esac
done

PASS=0; FAIL=0; WARN=0
ok()   { printf '[PASS] %s\n' "$*"; PASS=$((PASS + 1)); }
ko()   { printf '[FAIL] %s\n' "$*"; FAIL=$((FAIL + 1)); }
warn() { printf '[WARN] %s\n' "$*"; WARN=$((WARN + 1)); }
info() { printf '[INFO] %s\n' "$*"; }

IS_TERMUX=0
case "${PREFIX:-}" in *com.termux*) IS_TERMUX=1 ;; esac
if [ "$IS_TERMUX" -eq 0 ]; then
  warn "Exécution hors Termux détectée (PREFIX=${PREFIX:-?}) — certaines vérifications téléphone sont sautées."
fi

echo "=== PhoneNAS — vérification de faisabilité ==="
echo "Date : $(date -u '+%Y-%m-%dT%H:%M:%SZ')"
echo "Noyau : $(uname -a)"
echo

echo "--- 1. Environnement de base ---"
check_cmd() {
  if command -v "$1" >/dev/null 2>&1; then
    ok "commande '$1' disponible : $("$1" --version 2>&1 | head -n1)"
  else
    ko "commande '$1' absente${2:+ — $2}"
  fi
}
check_cmd python3 "pkg install python"
if command -v python3 >/dev/null 2>&1; then
  python3 -c 'import sys; sys.exit(0 if sys.version_info >= (3, 11) else 1)' \
    && ok "python3 >= 3.11 ($(python3 -c 'import platform; print(platform.python_version())'))" \
    || ko "python3 < 3.11 — 'pkg upgrade python' requis"
fi
check_cmd pip3 || check_cmd pip "pkg install python-pip (ou python -m ensurepip)"
check_cmd sqlite3
check_cmd sv "pkg install runit — requis pour superviser phonenas-api/collector/scheduler"
check_cmd nginx "nginx est déjà présent selon le cahier §15"
check_cmd rsync
check_cmd restic "optionnel : pkg install restic"

echo
echo "--- 2. Lecture des capteurs (Phase 0, J1) ---"
# /sys/class/thermal
found_thermal=0
for tz in /sys/class/thermal/thermal_zone*; do
  [ -e "$tz/temp" ] || continue
  val=$(cat "$tz/temp" 2>/dev/null || echo "?")
  type=$(cat "$tz/type" 2>/dev/null || echo "?")
  info "thermal_zone: type=$type temp_raw=${val}"
  found_thermal=1
done
if [ "$found_thermal" -eq 1 ]; then ok "/sys/class/thermal lisible"; else ko "/sys/class/thermal illisible ou vide"; fi

# /sys/class/power_supply (batterie)
found_batt=0
for ps in /sys/class/power_supply/*; do
  [ -d "$ps" ] || continue
  name=$(basename "$ps")
  if [ -f "$ps/capacity" ]; then
    info "power_supply $name: capacity=$(cat "$ps/capacity")% status=$(cat "$ps/status" 2>/dev/null || echo '?') health=$(cat "$ps/health" 2>/dev/null || echo '?') temp=$(cat "$ps/temp" 2>/dev/null || echo '?') voltage_now=$(cat "$ps/voltage_now" 2>/dev/null || echo '?')"
    found_batt=1
  fi
done
if [ "$found_batt" -eq 1 ]; then ok "/sys/class/power_supply (batterie) lisible"; else warn "batterie illisible via /sys — repli sur termux-battery-status"; fi

# /proc
for f in /proc/stat /proc/meminfo /proc/loadavg /proc/uptime /proc/net/dev; do
  if head -n1 "$f" >/dev/null 2>&1; then ok "$f lisible"; else ko "$f illisible"; fi
done

# Termux:API (optionnel mais utilisé : batterie, SMS, charge)
if command -v termux-battery-status >/dev/null 2>&1; then
  if termux-battery-status >/tmp/phonenas-battery.json 2>/tmp/phonenas-battery.err; then
    ok "termux-battery-status : $(cat /tmp/phonenas-battery.json)"
  else
    warn "termux-battery-status en erreur : $(cat /tmp/phonenas-battery.err 2>/dev/null | head -n1) — Termux:API installé et autorisée ?"
  fi
else
  warn "termux-battery-status absent — pkg install termux-api (+ app Termux:API) pour batterie fine et SMS"
fi
command -v termux-sms-send >/dev/null 2>&1 && ok "termux-sms-send présent (notifications SMS, FR-D02)" \
  || warn "termux-sms-send absent — SMS indisponibles (Telegram/ntfy/e-mail restent possibles)"
command -v termux-wake-lock >/dev/null 2>&1 && ok "termux-wake-lock présent" \
  || warn "termux-wake-lock absent — 'pkg install termux-api' recommandé (R3)"

echo
echo "--- 3. Installation des dépendances Python (venv jetable) ---"
VENV_DIR="$HOME/phonenas-feasibility-venv"
DEPS=(
  "fastapi<0.100"   # ADR-10 : 0.100+ impose Pydantic v2 (pydantic-core/Rust indisponible sur Termux)
  uvicorn
  "pydantic<2"      # ADR-10 : pure Python
  "SQLAlchemy[asyncio]"
  aiosqlite
  alembic
  APScheduler
  httpx
  argon2-cffi
  PyJWT
  pyotp
  aiofiles
)
if [ "$SKIP_PIP" -eq 1 ]; then
  warn "--skip-pip : étape d'installation ignorée"
else
  info "Création du venv $VENV_DIR (peut prendre 2 à 5 minutes sur le téléphone…)"
  rm -rf "$VENV_DIR"
  if python3 -m venv "$VENV_DIR"; then
    # shellcheck disable=SC1091
    . "$VENV_DIR/bin/activate"
    python -m pip install --quiet --upgrade pip
    for dep in "${DEPS[@]}"; do
      if python -m pip install --quiet "$dep"; then
        ok "pip install $dep"
      else
        ko "pip install $dep"
      fi
    done
    echo
    info "Test d'import de chaque module :"
    python - <<'PY'
import importlib
modules = ["fastapi", "uvicorn", "pydantic", "sqlalchemy",
           "aiosqlite", "alembic", "apscheduler", "httpx", "argon2", "jwt",
           "pyotp", "aiofiles"]
for m in modules:
    try:
        importlib.import_module(m)
        print(f"[PASS] import {m}")
    except Exception as exc:  # noqa: BLE001 — rapport de faisabilité, on veut TOUT voir
        print(f"[FAIL] import {m} : {exc}")
PY
    deactivate
    if [ "$KEEP_VENV" -eq 0 ] && [ "$FAIL" -eq 0 ]; then
      rm -rf "$VENV_DIR"
      info "Venv jetable supprimé (--keep-venv pour le conserver)"
    else
      info "Venv conservé : $VENV_DIR (nettoyage : rm -rf $VENV_DIR)"
    fi
  else
    ko "python3 -m venv a échoué — pkg install python-venv requis ?"
  fi
fi

echo
echo "--- 4. Espace disque ---"
df -h "${PREFIX:-/}" | tail -n1 | awk '{print "[INFO] FS "$1" : "$2" total, "$4" libres ("$5" utilisé)"}'

echo
echo "=== BILAN ==="
echo "PASS=$PASS  FAIL=$FAIL  WARN=$WARN"
if [ "$FAIL" -gt 0 ]; then
  echo "RÉSULTAT : ÉCHEC — voir les lignes [FAIL] ci-dessus (transporter la sortie complète dans docs/FAISABILITE_TERMUX.md)"
  exit 1
fi
echo "RÉSULTAT : OK (avec éventuels avertissements) — reporter ce résumé dans docs/FAISABILITE_TERMUX.md (section Résultats téléphone)"
exit 0
