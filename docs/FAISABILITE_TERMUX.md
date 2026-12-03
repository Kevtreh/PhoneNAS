# Faisabilité Termux — PhoneNAS (Phase 0)

**Objectif** : vérifier, *avec preuves*, que la stack retenue par le cahier des charges (§10) est installable et lisible sur le matériel cible (Google Pixel 2 XL, Termux, sans root), ou arrêter une alternative documentée. C'est le critère de sortie **J1**.

> Exécuté le **2026-11-30** par l'utilisateur sur le téléphone (SSH Termux, `kevtreh@192.168.1.24:8022`, uid `u0_a190`). Sortie complète dans `RAPPORT_J1_2026-11-30.md`. Vérification croisée côté PC (Linux x86_64) consignée ci-dessous.

## 1. Matrice des dépendances (preuves croisées)

| Dépendance | Rôle | Preuve PC (Linux, 2026-11-30) | Preuve Pixel (2026-11-30) | Risque |
|---|---|---|---|---|
| `fastapi` | API | ✅ 0.165.0 | ❌ **0.100+ possible en pratique mais 0.165 impose Pydantic v2 ; Pydantic v2 non installable (voir pydantic-core)** | **Élevé → ADR-10** |
| `uvicorn` (sans `[standard]`) | ASGI | ✅ 0.55.0 | ✅ installé et importé (0.55.0) | Faible |
| `pydantic` 2 + `pydantic-core` | Validation | ✅ 2.14.4 / 2.50.5 | ❌ **Aucun wheel `android` pour aucune version (PyPI, 140 fichiers vérifiés)** ; `rustup` refuse la cible `aarch64-unknown-linux-android` | **Élevé (R1) → ADR-10** |
| `pydantic-settings` | Config | ✅ | ❌ (lié à pydantic v2) | Résolu sans objet si Pydantic v1 |
| `SQLAlchemy[asyncio]` + `aiosqlite` | ORM / SQLite WAL | ✅ 2.1.9 / 0.22.1 | ✅ installés et importés | Faible (ADR-02 validée) |
| `alembic` | Migrations | ✅ 1.20.1 | ✅ installé et importé | Faible |
| `APScheduler` | Planificateur | ✅ 3.11.3 | ✅ installé et importé | Faible |
| `httpx` | Client HTTP async | ✅ 0.29.0 | ✅ installé et importé | Faible |
| `argon2-cffi` | Hachage | ✅ (wheel Linux) | ⏸️ **NON VALIDÉ** — wheel `android` absent (PyPI vérifié) ; build CMake interrompu après ~10 min (load ≈ 11) | **Moyen → à reprendre** |
| `PyJWT` / `pyotp` / `aiofiles` | Jetons / 2FA / fichiers | ✅ | ✅ installés et importés | Faible |
| `slowapi` | Rate-limit (cahier « ou middleware maison ») | Non retenu | — | Middleware maison (ADR-09) |
| `psutil` | Métriques (extra `[system]`) | Non installé par défaut | Non testé | Providers lisent `/proc` ; `pkg install python-psutil` existe si besoin |
| `WsgiDAV` | WebDAV (Phase 3) | Non testé | Non testé | À valider au J4 |
| Node.js / front | **Interdit sur le téléphone** | ✅ build : 77,78 Ko gzip | Front compilé PC transféré (ADR-04) | nul |

Dépendances système côté Termux (`pkg install`) : `python python-pip sqlite runit nginx termux-api termux-services` (+ `rsync` et `restic` manquants, `clang` si builds repris).

## 2. Résultats sandbox PC (2026-11-30)

**Backend** (Python 3.11.2) : `pytest` 3 passed (squelette) ; `ruff check` + `ruff format --check` OK ; `mypy --strict` 0 erreur ; couverture 60 % (cible ≥ 70 % à J2).
**Frontend** (Node v22.22.3) : build OK — **77,78 Ko gzip** ; vitest 1/1 ; eslint/tsc/prettier propres ; 406 paquets (`npm ci`).
**Vérification croisée ADR-10** (venv Linux, copie exacte de l'arbre `origin/main`) : `pytest` **6 passed** ; `ruff` OK ; `mypy --strict` OK — fastapi 0.99.1 + pydantic 1.10.27. La configuration ADR-10 fonctionne sur Linux ; elle contourne `pydantic-core` sur le téléphone.

## 3. Procédure exécutée sur le Pixel (2026-11-30)

1. Installation outils : Git, GitHub CLI ; `gh auth` (compte Kevtreh).
2. SSH Termux : `ssh -p 8022 kevtreh@192.168.1.24` — OK, `u0_a190`, `PREFIX=/data/data/com.termux/files/usr`.
3. Transfert `check-termux.sh` (`scp -O`) puis exécution — capteurs illisibles, install partielle.
4. Interruption manuelle de `argon2-cffi` (~10 min, load 11) ; compléments par venvs ciblés (`~/phonenas-feasibility-alt`).
5. Erreur bloquante pydantic-core : `SOABI cpython-314-aarch64-linux-android` non supporté par rustup.
6. Alternative testée : `pip install 'pydantic<2' 'fastapi<0.100'` → **fastapi 0.99.1 + pydantic 1.10.27, IMPORT_OK**.

Pour rejouer : `bash deploy/termux/check-termux.sh [--skip-pip|--keep-venv]` dans Termux.

## 4. Résultats téléphone (Pixel 2 XL, 2026-11-30)

**Environnement** : `Linux localhost 4.4.223-g52750b8f2138-ab6846512 #1 SMP PREEMPT Fri Sep 18 09:49:34 UTC 2020 aarch64 Android` · uid `10190` · Python **3.14.10** · pip **26.3**.

| Vérification | Résultat | Date | Remarque |
|---|---|---|---|
| python3 ≥ 3.11 | ✅ PASS | 2026-11-30 | Python 3.14.10 (Termux) |
| pip3 | ✅ PASS | 2026-11-30 | pip 26.3 |
| `sqlite3` (CLI) | ❌ FAIL | 2026-11-30 | Binaire absent ; **module Python `sqlite3` 3.54.1 présent** |
| `sv` / runit | ✅ PASS | 2026-11-30 | `sv` opérationnel |
| nginx | ✅ PASS | 2026-11-30 | Présent (1.31.10) |
| `rsync` | ❌ FAIL | 2026-11-30 | Absent — non bloquant (transferts `scp -O`) ; requis si backups rsync Phase 3 |
| `restic` | ❌ FAIL | 2026-11-30 | Absent — optionnel |
| `/sys/class/thermal` lisible | ❌ FAIL | 2026-11-30 | Aucune zone lisible (Android/SELinux, pas de root) — **R2 confirmé** |
| `/sys/class/power_supply` lisible | ⚠️ WARN | 2026-11-30 | Batterie illisible via sysfs |
| `/proc/*` lisible | ⚠️ PARTIEL | 2026-11-30 | `/proc/meminfo` lisible ; `/proc/stat`, `/proc/loadavg`, `/proc/uptime`, `/proc/net/dev` refusés ; `uptime(1)` fonctionne (load 10–11 pendant le build) |
| `termux-battery-status` | ⚠️ WARN | 2026-11-30 | Absent (Termux:API non installée) |
| `termux-sms-send` | ⚠️ WARN | 2026-11-30 | Absent — SMS indisponibles (Telegram/ntfy/e-mail restent possibles) |
| `termux-wake-lock` | ✅ PASS | 2026-11-30 | Présent |
| pip install + import des deps | ❌ PARTIEL | 2026-11-30 | Voir §4.1 |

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
| `fastapi`, `pydantic`, `pydantic-settings` | ❌ | `pip install fastapi` échoue sur `pydantic-core` : maturin tente de compiler en Rust ; rustup refuse la cible `aarch64-unknown-linux-android` ; **aucune version de `pydantic-core` (2.0.0 → 2.50.5) ne publie de wheel `android`** (vérification PyPI) |
| `argon2-cffi` | ⏸️ NON VALIDÉ | Compilation interrompue après ~10 min (load 11) ; aucun résultat exploitable ; le paquet système `argon2` existe côté Termux |

Erreur exacte (extrait) :

```text
Python reports SOABI: cpython-314-aarch64-linux-android
Computed rustc target triple: aarch64-unknown-linux-android
Target triple not supported by rustup: aarch64-unknown-linux-android
ERROR: Failed to build 'pydantic-core' when installing build dependencies for pydantic-core
```

### 4.2 Alternative documentée (ADR-10, appliquée sur `main` le 2026-11-30)

```sh
python3 -m venv ~/phonenas-feasibility-alt
~/phonenas-feasibility-alt/bin/python -m pip install 'pydantic<2' 'fastapi<0.100'
```

Résultat : **pydantic 1.10.27 + fastapi 0.99.1 installés et importés** (`IMPORT_OK`). Appliquée sur la lignée `main` (config `Settings` → `dataclass`, `pydantic-settings` supprimé). Vérifiée fonctionnelle sur Linux (6 tests verts).

**Non retenu** (lignée `main`) : compiler Rust/maturin sur le device — rustup refuse la cible ; avec le Rust de `pkg` (pas rustup), le triple `aarch64-linux-android` est natif et la compilation pourrait aboutir, mais temps/RAM incertains. **Point ouvert à retester avant de valider ADR-10 définitivement** : `pkg install rust maturin clang` puis `pip install pydantic-core` (voir §6).

**Repli intermédiaire possible** (non encore testé) : `fastapi 0.115.x` accepte `pydantic>=1.7.4,<3` (vérifié sur PyPI : requires_dist de fastapi 0.100.0/0.109.0/0.115.0) — pydantic v1 avec une fastapi beaucoup plus récente que 0.99.1 ; seule fastapi ≥ 0.165 impose `pydantic>=2.9`.

## 5. Décision ADR-02 — SQLite vs MariaDB : **Validée**

Preuves : côté PC, `aiosqlite` 0.22.1 + SQLAlchemy 2.1.9 + alembic 1.20.1 ; côté téléphone, module Python `sqlite3` **3.54.1** présent, `aiosqlite` importé avec succès. Zéro service supplémentaire, empreinte RAM minimale. MariaDB non retenu (démon permanent, flash). `sqlite3` CLI absent (sans impact — le module Python est utilisé).

## 6. Devis restants avant de fermer J1

1. **Argon2id** : reprendre le build avec toolchain Termux — `pkg install clang make` puis `pip install argon2-cffi` (le build vendored dure normalement 1–3 min ; l'interruption à ~10 min suggère un C compiler absent ou un timeout) ; sinon `pkg search argon2` / paquet Termux ; sinon repli documenté `hashlib.scrypt` (stdlib, mémoire-dur, NIST RFC 7914 — écart au cahier §8.3 « Argon2id », validation requise).
2. **Pydantic v2 (option cahier-conforme)** : `pkg install rust` (fournit `aarch64-linux-android` nativement, contrairement à rustup) puis `pip install pydantic-core` — à retester, durée/RAM incertaines.
3. **`pkg search pydantic ; pkg search fastapi`** — Termux publie parfois des paquets Python précompilés (`python-pydantic`) : solution zéro-build si elle existe.
4. **fastapi 0.115.x + pydantic v1** : intermédiaire réaliste si (2) et (3) échouent.
5. **Termux:API** : `pkg install termux-api` + installer l'app Termux:API et accorder les permissions (batterie, SMS) — sinon les capteurs batterie restent indisponibles (R2), affichage « indisponible » propre.
6. **Rsync** : `pkg install rsync` (sauvegardes Phase 3) — non bloquant Phase 0.
7. `/proc` majoritairement illisible sans root → les providers liront `/proc/meminfo` (disponible), `uptime(1)` et `/sys` si lisible ; le reste via Termux:API ou « indisponible » (cahier §8.2).

## 7. Critère de sortie J1

- [x] Sortie réelle du Pixel capturée et reportée (§4) — **PARTIEL** : capteurs sysfs illisibles (R2 confirmé), `/proc` majoritairement refusé (meminfo OK)
- [x] ADR-02 **Validée** (SQLite WAL)
- [ ] ADR-10 : **non appliquée sur cette branche** — stack imposée par le cahier (§10.1) ; alternatives listées en §4.2 et §6 ; **validation explicite du demandeur requise**
- [ ] `argon2-cffi` validé sur le Pixel (ou repli validé et documenté)
- [ ] Termux:API installée et `termux-battery-status` fonctionnel (sinon R2 assumé : « indisponible »)
- [ ] `check-termux.sh` rejoué : bilan sans FAIL bloquant
- [ ] **J1 coché → Phase 1 peut démarrer**

## 8. Report des essais Pixel (2026-11-30)

Le demandeur autorise le démarrage de l’implémentation et reporte les essais
sur téléphone à la fin du développement. J1 reste PARTIEL, non validé.
Pydantic v2 et Argon2id restent les choix cibles. Aucun repli scrypt ni
Pydantic v1 n’est adopté par ce report. Les permissions Android, la compilation
des dépendances et les budgets RAM/CPU devront être revérifiés avant déploiement.

Premier lot : `providers/system.py` (CPU différentiel, RAM, stockage, uptime),
`providers/collector.py` (isolation par timeout et tampon borné). Les lecteurs
utilisent `asyncio.to_thread` pour les accès fichiers locaux. L’expiration cesse
d’attendre un lecteur, mais ne peut pas tuer un thread déjà en cours : ces
providers sont réservés aux fichiers locaux, jamais à des montages réseau.
Pas encore de tâche périodique ni d’API de métriques publique : le branchement
attend l’authentification, les migrations et la collecte persistante.
