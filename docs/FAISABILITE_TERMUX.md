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

## 3. Procédure de vérification sur le Pixel

Exécutée le **2026-11-30** via SSH (`kevtreh@192.168.1.24:8022`, clé `id_ed25519_taimen_client`, utilisateur Termux `u0_a190`). Le script a été transféré en `~/phonenas-j1-check/check-termux.sh` avec `scp -O` (impératif : le `sshd` Termux ne gère pas SFTP), puis lancé avec `bash`.

```sh
# Depuis le PC (session Phase 0)
scp -O -P 8022 -i ~/.ssh/id_ed25519_taimen_client deploy/termux/check-termux.sh \
  kevtreh@192.168.1.24:~/phonenas-j1-check/check-termux.sh
ssh -p 8022 -i ~/.ssh/id_ed25519_taimen_client kevtreh@192.168.1.24 \
  "bash ~/phonenas-j1-check/check-termux.sh"
```

Le script vérifie : python ≥ 3.11, `sqlite3`, `sv`, `nginx`, `rsync` ; lisibilité de `/sys/class/thermal/thermal_zone*/temp`, `/sys/class/power_supply/*/capacity|status|health|temp|voltage_now`, `/proc/{stat,meminfo,loadavg,uptime,net/dev}` ; présence de `termux-battery-status`, `termux-sms-send`, `termux-wake-lock` ; **installation réelle des 13 dépendances** dans `~/phonenas-feasibility-venv` avec test d'import. Il n'écrit nulle part ailleurs hors venv jetable et `/tmp`.

> **Limite de l'exécution** : l'étape `argon2-cffi` a lancé une compilation CMake qui a saturé le CPU (load ≈ 11). Le process a été interrompu volontairement après ~10 min pour ne pas dégrader le téléphone. Les résultats ci-dessous couvrent tout ce qui a été observé avant l'arrêt, complété par des tests ciblés dans un second venv (`~/phonenas-feasibility-alt`).

## 4. Résultats téléphone (Pixel 2 XL, 2026-11-30)

**Environnement** : `Linux localhost 4.4.223-g52750b8f2138-ab6846512 #1 SMP PREEMPT Fri Sep 18 09:49:34 UTC 2020 aarch64 Android` · `PREFIX=/data/data/com.termux/files/usr` · uid `10190` (`u0_a190`).

| Vérification | Résultat | Date | Remarque |
|---|---|---|---|
| python3 ≥ 3.11 | ✅ PASS | 2026-11-30 | Python **3.14.10** (Termux) |
| pip3 | ✅ PASS | 2026-11-30 | pip **26.3** |
| `sqlite3` (CLI) | ❌ FAIL | 2026-11-30 | Binaire absent ; **module Python `sqlite3` 3.54.1 présent** (voir ADR-02) |
| `sv` / runit | ✅ PASS | 2026-11-30 | `usage: sv [-v] [-w sec] command service ...` |
| nginx | ✅ PASS | 2026-11-30 | Présent (1.31.10 selon le plan hotspot) |
| `rsync` | ❌ FAIL | 2026-11-30 | Absent — non bloquant Phase 0 (transferts via `scp -O`) ; à installer si sauvegardes rsync en Phase 3 |
| `restic` | ❌ FAIL | 2026-11-30 | Absent — optionnel |
| `/sys/class/thermal` lisible | ❌ FAIL | 2026-11-30 | Aucune zone thermal lisible (Android/SELinux, pas de root) — **R2 confirmé** |
| `/sys/class/power_supply` lisible | ⚠️ WARN | 2026-11-30 | Batterie illisible via sysfs |
| `/proc/*` lisible | ⚠️ PARTIEL | 2026-11-30 | `/proc/meminfo` lisible ; `/proc/stat`, `/proc/loadavg`, `/proc/uptime`, `/proc/net/dev` refusés. `uptime` fonctionne (load 10–11 pendant le build). |
| `termux-battery-status` | ⚠️ WARN | 2026-11-30 | Absent (Termux:API non installée) |
| `termux-sms-send` | ⚠️ WARN | 2026-11-30 | Absent — SMS indisponibles (Telegram/ntfy/e-mail restent possibles) |
| `termux-wake-lock` | ✅ PASS | 2026-11-30 | Présent |
| pip install + import des 13 deps | ❌ PARTIEL | 2026-11-30 | Détail dans le tableau ci-dessous |

### 4.1 Détail des dépendances Python sur le Pixel

| Dépendance | Résultat | Preuve |
|---|---|---|
| `uvicorn` 0.55.0 | ✅ | installé et importé |
| `SQLAlchemy[asyncio]` 2.1.9 | ✅ | installé et importé |
| `aiosqlite` 0.22.1 | ✅ | installé et importé |
| `alembic` 1.20.1 | ✅ | installé et importé |
| `APScheduler` 3.11.3 | ✅ | installé et importé |
| `httpx` 0.29.0 | ✅ | installé et importé |
| `PyJWT`, `pyotp`, `aiofiles` | ✅ | installés et importés dans `~/phonenas-feasibility-alt` |
| `fastapi`, `pydantic`, `pydantic-settings` | ❌ | `pip install fastapi` échoue sur `pydantic-core` : maturin tente de compiler en Rust, `rustup` refuse la cible `aarch64-unknown-linux-android`. Aucune version de `pydantic-core` (2.0.0 → 2.50.5) ne publie de wheel `android` (vérification PyPI). |
| `argon2-cffi` | ⏸️ NON VALIDÉ | Compilation CMake lancée par le build, interrompue après ~10 min (load 11) ; aucun résultat d'installation exploitable. Le paquet système `argon2` (bibliothèque C) existe côté Termux. |

**Erreur exacte (extrait)** :

```text
Python reports SOABI: cpython-314-aarch64-linux-android
Computed rustc target triple: aarch64-unknown-linux-android
Target triple not supported by rustup: aarch64-unknown-linux-android
Rust not found, installing into a temporary directory
ERROR: Failed to build 'pydantic-core' when installing build dependencies for pydantic-core
```

### 4.2 Alternative documentée au blocage pydantic v2 (R1)

Testée sur le Pixel dans un venv distinct :

```sh
python3 -m venv ~/phonenas-feasibility-alt
~/phonenas-feasibility-alt/bin/python -m pip install 'pydantic<2' 'fastapi<0.100'
```

Résultat : **pydantic 1.10.27 + fastapi 0.99.1 installés et importés avec succès** (`IMPORT_OK pydantic 1.10.27 fastapi 0.99.1`).

**Alternative retenue** (à implémenter avant Phase 1, sous forme d'ADR-10) : épingler `fastapi<0.100` et `pydantic<2`, supprimer `pydantic-settings` (config `Settings` remplacée par un `dataclass` lisant `os.environ`), et écrire les modèles Phase 1 avec la syntaxe Pydantic v1. `pydantic-core` disparaît donc de la chaîne. Le reste de la stack (SQLAlchemy, aiosqlite, alembic, APScheduler, httpx, PyJWT, pyotp, aiofiles) est confirmé installable sur le téléphone.

**Non retenu** : compiler Rust/maturin sur le device (paquets `rust` 1.100.0 et `maturin` disponibles) — temps de build et RAM incompatibles avec la cible < 150 Mo / faible CPU, et aucune garantie que la cible Android soit acceptée.

## 5. Décision ADR-02 — SQLite vs MariaDB (sur preuve)

**Preuves PC** : `aiosqlite` 0.22.1 + SQLAlchemy 2.1.9 + alembic 1.20.1 installés et fonctionnels.

**Preuves Pixel (2026-11-30)** : `aiosqlite` 0.22.1, SQLAlchemy 2.1.9 et alembic 1.20.1 installés et importés sur le téléphone ; module Python `sqlite3` **3.54.1** disponible (le binaire CLI `sqlite3` est absent, mais l'accès asynchrone passe par `aiosqlite`, qui utilise la bibliothèque SQLite native de Python). SQLite WAL natif, zéro service supplémentaire, empreinte mémoire minimale (contrainte < 150 Mo). MariaDB ajouterait un démon permanent (RAM, flash) pour un besoin couvert à cette échelle (mono-utilisateur, écriture par lots).

**Options si un échec apparaît sur le téléphone** :
- `pydantic-core` sans wheel → **alternative retenue : pydantic v1 (§4.2)** ; compilation Rust écartée.
- MariaDB souhaité malgré tout → `pkg install mariadb`, révision SQLAlchemy (URL `mysql+aiomysql://…`) + `aiomysql`, et nouvelle ADR.

**Décision** : **SQLite (WAL) par défaut**, conformément au cahier §9.6. **ADR-02 : Validée** sur la base des preuves Pixel ci-dessus. Le blocage restant concerne la couche validation (pydantic), pas le choix de persistance.

## 6. Contraintes et risques identifiés (mise à jour du registre)

- **R1 confirmé bloquant pour la stack initiale** : `pydantic-core` (Rust) n'a aucun wheel Android et ne compile pas avec le SOABI `cpython-314-aarch64-linux-android`. Alternative documentée §4.2 (pydantic v1) à implémenter avant Phase 1. `argon2-cffi` reste non validé (build CMake trop lourd, à retenter avec le paquet système `argon2`).
- **R2 confirmé** : `/sys/class/thermal` et `/sys/class/power_supply` sont illisibles sur ce kernel Android ; `dumpsys` est absent et Termux:API n'est pas installée. Le provider devra exposer « indisponible » proprement (cahier §8.2) ou utiliser Termux:API après installation.
- **R5** : venv jetable supprimé après succès (`--keep-venv` pour debug) ; les écritures disque du check sont minimales.
- **R3** : aucun paquet système installé par le script hors venv ; `install.sh` demande confirmation et ne touche ni au hotspot ni au MikroTik. Aucune modification du hotspot/MikroTik lors de cette session.
- **Nouveau constat** : `/proc/stat`, `/proc/loadavg`, `/proc/uptime` et `/proc/net/dev` sont refusés sans root ; `uptime` et `/proc/meminfo` fonctionnent. Les providers Linux devront prévoir des replis (Phase 1).

## 7. Critère de sortie J1

- [x] Section 4 remplie avec la sortie réelle du Pixel (et tests ciblés complémentaires)
- [ ] Aucune dépendance bloquante, **ou** alternative choisie et documentée ci-dessus — **PARTIEL** : alternative pydantic v1 choisie et prouvée installable (§4.2), mais **non encore implémentée** dans `pyproject.toml` / `config.py` ; `argon2-cffi` non validé
- [x] ADR-02 repassée « Validée » (preuves Pixel)
- [x] `SUIVI_PROJET.md` mis à jour (tableau de bord, journal, rapport de session)

**J1 reste OUVERT (PARTIEL). La Phase 1 ne démarre pas** tant que l'ADR-10 n'est pas appliquée et `argon2-cffi` validé.
