# Faisabilité Termux — PhoneNAS (Phase 0)

**Objectif** : vérifier, *avec preuves*, que la stack retenue par le cahier des charges (§10) est installable et lisible sur le matériel cible (Google Pixel 2 XL, Termux, sans root), ou arrêter une alternative documentée. C'est le critère de sortie **J1**.

> ⚠️ **Le sandbox de développement n'est pas le téléphone.** Les résultats « PC » ci-dessous prouvent que le code compile, passe les tests et que les versions existent sur PyPI/npm. Ils ne prouvent **pas** l'installabilité sur Android/bionic aarch64. Seule l'exécution du script `deploy/termux/check-termux.sh` sur le Pixel lève les doutes ; le résultat doit être reporté dans la section « Résultats téléphone » plus bas.

## 1. Matrice des dépendances et ce qui est vérifié où

| Dépendance | Rôle | Preuve PC (Linux x86_64, 2026-11-30) | À vérifier sur le téléphone | Risque |
|---|---|---|---|---|
| `fastapi` 0.165.0 | API | ✅ installée, tests verts | `pip install fastapi` dans le venv | Faible |
| `uvicorn` 0.55.0 (**sans** `[standard]`) | ASGI | ✅ installée | idem | **Faible** : `uvicorn[standard]` tire `uvloop` (Cython) — écarté volontairement ; SSE n'en a pas besoin |
| `pydantic` 2.14.4 + `pydantic-core` 2.50.5 | Validation | ✅ installée | **Critique** : `pydantic-core` est en Rust ; les wheels `android_24_aarch64` doivent exister ou la lib compile via Rust/maturin | **Élevé** (R1) |
| `pydantic-settings` 2.16.3 | Config | ✅ installée | idem | Faible |
| `SQLAlchemy[asyncio]` 2.1.9 + `aiosqlite` 0.22.1 | ORM / SQLite WAL | ✅ installée | Pure Python + `sqlite3` système (`pkg install sqlite`) | Faible |
| `alembic` 1.20.1 | Migrations | ✅ installée | Pure Python | Faible |
| `APScheduler` 3.11.3 | Planificateur | ✅ installée | Pure Python (pin `<4` : l'API 4.x casserait le code) | Faible |
| `httpx` 0.29.0 | Client HTTP async | ✅ installée | Pure Python | Faible |
| `argon2-cffi` (+`argon2-cffi-bindings`) | Hachage | ✅ installée | Bindings C : précompilés `android` dispo ou compilation via clang Termux | Moyen |
| `PyJWT` 2.15.1 | Jetons | ✅ installée | Pure Python | Faible |
| `pyotp` 2.12.2 | 2FA TOTP | ✅ installée | Pure Python | Faible |
| `aiofiles` 25.1.0 | Fichiers NAS | ✅ installée | Pure Python | Faible |
| `slowapi` | Rate-limit (cahier §10.1, « ou middleware maison ») | Non retenu | — | Middleware maison minimal prévu Phase 1 (moins de dépendances) |
| `psutil` | Métriques (option) | Non retenu par défaut | Providers lisent `/proc` et `/sys` directement ; `psutil` en extra `[system]` si besoin | `pkg install python-psutil` existe aussi côté Termux |
| `structlog` | Logs (option) | Non retenu | `logging` standard + formateur JSON maison | — |
| `WsgiDAV` | WebDAV (S, Phase 3) | Non testé | À valider au J4 | Moyen |
| Node.js / front | **Interdit sur le téléphone** | ✅ build PC : 77,78 Ko gzip | Front compilé sur PC puis transféré (ADR-04) | nul |

Dépendances système attendues côté Termux (`pkg install`) : `python python-pip sqlite runit nginx rsync termux-api termux-services` (+ `restic` optionnel, `openssh` si transfert par scp).

## 2. Résultats sandbox PC (2026-11-30)

**Backend** (Python 3.11.2, Debian) : `pip install -e ".[dev]"` OK — versions gelées listées ci-dessus ; `pytest` **3 passed** ; `ruff check` et `ruff format --check` OK ; `mypy --strict` **0 erreur** ; couverture 60 % sur le squelette (les vraies cibles arrivent en Phase 1, KPI ≥ 70 %).

**Frontend** (Node v22.22.3 / npm 10.9.8) : `npm ci` OK (406 paquets) ; `npm run build` OK — **77,78 Ko gzip** (budget NFR-PERF-11 « < 400 Ko compressés » : largement tenu) ; `vitest` **1/1** ; `eslint`, `tsc --noEmit`, `prettier --check` : propres.

**Qualité** : CI GitHub Actions (`.github/workflows/ci.yml`) exécutant lint + typage + tests + build ; `.pre-commit-config.yaml` pour la propreté rapide. Note : le hook `mypy` local a été volontairement laissé à la CI (évite de dupliquer les stubs dans pre-commit).

## 3. Procédure de vérification sur le Pixel (à exécuter par l'utilisateur)

Je n'ai pas d'accès direct au téléphone : **vous** lancez, dans Termux :

```sh
# 1. Paquets de base
pkg update && pkg install -y python python-pip sqlite runit nginx rsync termux-api

# 2. Récupérer le dépôt (depuis le PC : rsync -av --exclude node_modules --exclude .venv . phone:~/phonenas-backend/)
cd ~/phonenas-backend

# 3. Vérification complète (lecture capteurs + venv jetable d'installation)
bash deploy/termux/check-termux.sh
#   --skip-pip      : saute l'étape venv (rapide)
#   --keep-venv     : conserve le venv de test pour inspection
```

Le script vérifie : python ≥ 3.11, `sqlite3`, `sv`, `nginx`, `rsync` ; lisibilité de `/sys/class/thermal/thermal_zone*/temp`, `/sys/class/power_supply/*/capacity|status|health|temp|voltage_now`, `/proc/{stat,meminfo,loadavg,uptime,net/dev}` ; présence de `termux-battery-status`, `termux-sms-send`, `termux-wake-lock` ; **installation réelle des 13 dépendances** dans `~/phonenas-feasibility-venv` avec test d'import de chacune. Il n'écrit nulle part ailleurs et peut être relancé sans risque.

## 4. Résultats téléphone (à remplir avec la sortie du script)

| Vérification | Résultat | Date | Remarque |
|---|---|---|---|
| python3 ≥ 3.11 | ⬜ | | |
| `/sys/class/thermal` lisible | ⬜ | | |
| `/sys/class/power_supply` lisible | ⬜ | | |
| `/proc/*` lisible | ⬜ | | |
| `termux-battery-status` | ⬜ | | |
| pip install + import des 13 deps | ⬜ | | |
| `sv status` / runit | ⬜ | | |
| nginx, rsync | ⬜ | | |

## 5. Décision ADR-02 — SQLite vs MariaDB (sur preuve)

**Preuves PC** : `aiosqlite` 0.22.1 + SQLAlchemy 2.1.9 + alembic 1.20.1 installés et fonctionnels ; SQLite WAL natif, zéro service supplémentaire, empreinte mémoire minimale (contrainte < 150 Mo). MariaDB ajouterait un démon permanent (RAM, flash) pour un besoin couvert par SQLite à cette échelle (mono-utilisateur, écriture par lots).

**Options si un échec apparaît sur le téléphone** :
- `pydantic-core` sans wheel → vérifier `pkg search pydantic` (paquets Termux), sinon compiler Rust via `pkg install rust`, sinon dernier recours : épingler la dernière version avec wheel `android` disponible.
- MariaDB souhaité malgré tout → `pkg install mariadb`, révision SQLAlchemy (URL `mysql+aiomysql://…`) + `aiomysql`, et nouvelle ADR.

**Décision** : **SQLite (WAL) par défaut**, conformément au cahier §9.6. Statut ADR-02 : « À confirmer en Phase 0 » tant que la section 4 n'est pas remplie ; je repasserai l'ADR en « Validée » avec la preuve du téléphone (ou l'alternative documentée).

## 6. Contraintes et risques identifiés (mise à jour du registre)

- **R1 confirmé comme risque n°1** : `pydantic-core` (Rust) et `argon2-cffi-bindings` (C) sont les deux seules briques non pures Python. Le script tranche.
- **R2** : lectures `/sys/class/thermal` peuvent renvoyer des zones muettes selon le kernel — le provider ajoutera un repli `dumpsys thermalservice` si disponible (Phase 1), sinon « indisponible » propre (cahier §8.2).
- **R5** : venv jetable supprimé après succès (`--keep-venv` pour debug) ; les écritures disque du check sont minimales.
- **R3** : aucun paquet installé par le script hors venv ; `install.sh` demande confirmation et ne touche ni au hotspot ni au MikroTik.

## 7. Critère de sortie J1

- [ ] Section 4 remplie avec la sortie réelle du Pixel (ou des commandes équivalentes documentées)
- [ ] Aucune dépendance bloquante, **ou** alternative choisie et documentée ci-dessus
- [ ] ADR-02 repassée « Validée » ou rouverte avec l'alternative
- [ ] `SUIVI_PROJET.md` mis à jour (tableau de bord, journal, rapport de session)

**Tant que J1 n'est pas coché, la Phase 1 ne démarre pas.**
