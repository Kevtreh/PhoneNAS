# Rapport de validation — PC et Pixel simulé

Date : **2026-11-30**. Périmètre : construction Phase 1, tests exécutés dans
la sandbox Linux (Python 3.11), **aucune exécution sur Android**.

## Reproduction

```sh
python3 -m venv backend/.venv
backend/.venv/bin/pip install -e 'backend[dev]'
(cd frontend && npm ci)
python3 scripts/validate.py
```

Le script s’arrête au premier échec. Les migrations utilisent une base dans un
répertoire temporaire, sans lire ni modifier une base de production. Le script
ne contacte ni téléphone ni Telegram. Il n’installe et ne démarre aucun service.

## Résultats réellement obtenus

| Contrôle | Résultat |
|---|---|
| Backend pytest (unitaires/intégration API + mocks) | **28 passed** |
| Couverture backend | **87,52 %**, seuil 70 % satisfait |
| Ruff lint + format | OK, 22 fichiers formatés |
| mypy strict | OK, 14 fichiers applicatifs |
| Alembic upgrade head, SQLite temporaire | OK |
| Alembic check, correspondance ORM/schéma | Aucun écart détecté |
| Frontend ESLint / TypeScript / Prettier | OK |
| Vitest | **4 passed**, 2 fichiers |
| Build frontend | OK, JS **78,89 Ko gzip**, CSS **2,22 Ko gzip** |

Avertissements non bloquants : future flags React Router dans le test existant.
Il ne s’agit pas de tests navigateur E2E ni d’un audit des dépendances.

## Scénarios Pixel simulé

Fixtures **synthétiques**, stockées dans `backend/tests/fixtures/pixel/` ; elles
ne sont pas présentées comme des captures réelles du téléphone.

| Scénario | Preuve automatisée |
|---|---|
| RAM disponible, CPU/uptime refusés, sysfs absent | `test_pixel_denied_sources` |
| Batterie Termux:API disponible (76 %, 32,4 °C) | `test_pixel_api_available` |
| Batterie absente/invalide/types erronés | `test_pixel_invalid_battery` (6 cas) |
| Températures valides, données corrompues/hors plage | `test_thermal_and_services` |
| Services runit up/down, noms interdits | `test_thermal_and_services` |
| Nettoyage subprocess après annulation | `test_subprocess_cleanup` (processus Linux réel) |
| Notification température, cooldown 15 min | `test_telegram_mock` |
| Panne Telegram sans tempête de retries | `test_telegram_failure_no_storm` |
| SSE authentifié, 6 événements, état alerte | `test_sse_mock_and_services` |
| SSE fragmenté/commentaires/CRLF/JSON invalide | `frontend/src/test/sse.test.ts` |

`run_command` tue et récolte le processus à expiration/annulation. Les commandes
utilisées par les providers sont fixes (`termux-battery-status`, `sv status`) ;
les noms des services proviennent d’une liste configurée validée, pas de l’API.
Le code 1 de `sv status` peut décrire un service down et n’est pas assimilé à une
absence de mesure. Aucun start/stop/restart n’est exécuté.

## Sécurité et limites

- Argon2id : 19 MiB mémoire, 2 passes, parallélisme 1, au plus 2 vérifications
  simultanées ; le budget mémoire global n’a PAS été mesuré sur Pixel.
- Token d’accès uniquement en mémoire navigateur. SSE par `fetch` avec header
  Authorization ; aucun secret dans l’URL. Refresh cookie HttpOnly et Strict,
  Secure en production. Reconnexion SSE et tentative de renouvellement sur 401.
- La rotation refresh, le logout et le blocage après 5 échecs ont des tests API.
  Le limiteur reste en mémoire, mono-worker ; charge/concurrence à durcir.
- La notification Telegram est **simulée** : ni accès Internet réel ni réception
  d’un message ni intégration à l’APK ne sont validés. Ne pas activer les logs
  HTTP détaillés qui peuvent inclure une URL contenant le token du bot.
- Une simulation de Permission denied n’est pas un test du noyau/SELinux Android.
  Les wheels/compilations pour Python 3.14 Android ne sont pas testées ici.

## Critères restant ouverts — pas de fausse clôture

J1 matériel reste PARTIEL/REPORTÉ. J2 reste PARTIEL : ce rapport valide les tests
PC/mock du code présent, **pas l’achèvement du MVP ou de l’application complète**.

Restent à construire : agrégats et normalisation du stockage métrique, rétention
longue, réseau/fréquences CPU, historique complet/zoom, gestion comptes et rôles,
audit enrichi, détection/alerte de chute de service et durcissement reprise/pannes.
Les phases 2–6 (administration, NAS, accès distant, MikroTik, stabilisation) ne
sont pas implémentées et ne sont pas couvertes par ce rapport.

Avant livraison production : tests E2E navigateur, audit dépendances, mesures
RAM/CPU/écritures, vraie recette Pixel (`INSTALLATION_TERMUX.md`) et essai prolongé.

## Actualisation — lot agrégats et comptes (2026-11-30)

Les chiffres ci-dessus décrivent le lot précédent et sont conservés pour historique.
Dernier lancement **réussi** de `python3 scripts/validate.py` :

- **34 tests backend**, couverture **86,68 %** ; mypy strict 17 fichiers ; Ruff OK.
- **6 tests frontend** (dont composant comptes mocké), TypeScript/ESLint/Prettier OK.
- Build : **79,92 Ko JS gzip**, **2,27 Ko CSS gzip**.
- Migrations additives **0001→0003** sur SQLite temporaire + Alembic check OK.

Nouveaux scénarios : agrégats pondérés/min/max/count, idempotence sur retry,
rollback atomique, purge 24 h/14 j/365 j et conservation journalière ; débit réseau
avec reset de compteur ; fréquence CPU simulée ; création comptes, refus lecteur
et opérateur, protection de l’admin contre sa propre désactivation/rétrogradation,
révocation après changement de rôle et désactivation, validation des entrées et
non-exposition des hachages dans les réponses. La période maximale API est 720 h.

Tables normalisées nouvelles : `metric_samples`, `metric_1m`, `metric_1h`,
`metric_1d`. `metric_raw` JSON conservée pour les vues brutes 24 h et les données
existantes. Les nouveaux agrégats démarrent à la migration : pas de backfill
historique. Cette redondance et la différence de nommage par rapport à §11.1
restent à rationaliser ; aucun effacement de schéma existant. L’idempotence testée
concerne les valeurs normalisées et les agrégats, pas les snapshots JSON legacy.
Latence configurable et qualité Wi-Fi sont encore explicitement indisponibles.

La gestion des comptes est mono-worker. Les mutations sont sérialisées avec
relecture du rôle actif de l’administrateur. Ce n’est pas une preuve de sûreté
multi-instance ; cette topologie n’est pas supportée. Le frontend montre les
100 premiers comptes ; pagination et reset de mot de passe dans l’UI restent à
faire (reset déjà disponible dans l’API protégée).

Aucun test de compatibilité Android exécuté ; aucune phase 2–6 validée par ce lot.

## Actualisation — supervision et premier lot Phase 2 (2026-11-30)

Dernière exécution complète réussie de `python3 scripts/validate.py` :

| Contrôle | Résultat actuel |
|---|---|
| pytest | **48 passed** |
| Couverture backend | **89,11 %** |
| Ruff lint/format | OK, 35 fichiers |
| mypy strict | OK, 21 fichiers |
| Migrations SQLite 0001→0004 et Alembic check | OK, base temporaire |
| Tests frontend jsdom | **10 passed**, 5 fichiers |
| ESLint / TypeScript / Prettier / build | OK |
| Bundle | **81,90 Ko JS gzip**, **2,40 Ko CSS gzip** |

Nouveaux cas : PID/durée runit et transitions dédupliquées (unknown ne vaut pas
down), audit IP et filtres admin, sonde TCP mock/Wi-Fi fixture, MemFree/charge,
score explicable, durée du seuil thermique, parcours UI login→SSE→graphique→service
down→logout et zoom. Pas de navigateur E2E réel : parcours fonctionnel jsdom/fetch.

Actions services : trois mappings, flag désactivé, refus rôle/liste blanche,
aucun argument libre, confirmation UI, pré-audit indisponible empêchant l'exécution,
annulation et conflit, échec/timeout, budget 3/600 s durable après recréation du
moteur. Tous les runners de mutations sont mockés ; aucune commande runit réelle.
Le garde d'admission login a aussi un test de tentatives concurrentes : réservation
avant await, file bornée et un login réussi ne blanchit plus les échecs IP.

L'ancienne mention « J2 PARTIEL car zoom et détection absents » est remplacée par
ce bilan : recette fonctionnelle PC/mock acquise pour ce périmètre ; J2 matériel
et performance restent REPORTÉS. Processus/SMART S/C, finitions UI et vraie recette
navigateur sont conservés pour stabilisation. Phase 2 seulement commencée ; logs,
nettoyage, planification et règles d'automatisation restent à construire. Phases
3–6 non commencées. Aucun score de compatibilité ou de stabilité réelle n'est déduit.

## Actualisation — maintenance Phase 2 (2026-11-30)

`python3 scripts/validate.py` exécutée avec succès après le lot maintenance :

| Contrôle | Dernier résultat |
|---|---|
| Backend | **68 passed**, **89,26 %** de couverture |
| Ruff lint/format | OK, 47 fichiers |
| mypy strict | OK, 25 fichiers applicatifs |
| Migrations / Alembic check | **0001→0006**, SQLite temporaire, aucun écart |
| Frontend | **13 passed**, 6 fichiers de tests jsdom |
| TypeScript / ESLint / Prettier / build | OK |
| Bundle | **84,62 Ko JS gzip**, **2,45 Ko CSS gzip** |

Preuves supplémentaires : aperçus cleanup sans suppression, seuls fichiers
réguliers anciens admissibles sélectionnés, flag off, owner/expiry/usage unique,
symlinks/hardlinks, changement de racine/fichier, audit indisponible sans suppression.
Les seules suppressions réellement exercées concernent les répertoires temporaires
de tests, jamais un téléphone ou des fichiers du dépôt.

Logs : tail borné, format/colonnes sûres, symlinks refusés, SSE 6 snapshots,
source absente masquée ; messages libres/paramètres non réémis. Profils : persistance,
activation unique au niveau applicatif, personnalisation et garde thermique. Tâches :
cron, flag global off, purge locale testée sur SQLite temporaire, tick sans double
exécution, limite de fréquence, historique, désactivation et propriétaire révoqué.
Lifespan : collecte mockée, flush du lot à l’arrêt et aucune tâche collecteur/
planificateur orpheline après fermeture. UI : aperçu→confirmation explicite mockée,
jeton non affiché, rôle lecteur masqué et tail SSE/filtre sans token dans l’URL.

Durcissement transversal : pas d’input ni de nom de champ arbitraire dans les
réponses 422, exception ORM masquée en 503 sans SQL/paramètres, secrets exclus du
repr settings/credentials. Ces tests ciblés ne constituent pas un audit exhaustif
ni une validation TOTP/Phase 4.

Voir `MAINTENANCE_PHASE2.md` pour les limites (nettoyage plat, logs structurés
seulement, garde thermique au lancement, cron mono-instance et effets non atomiques).
La Phase 2 n’est PAS clôturée ; Phases 3 et 4 non démarrées, aucune compatibilité
Pixel/réception réseau réelle/performance ou stabilité prolongée attestée.

Derniers contrôles ajoutés au même lot : fichier modifié avec mtime restaurée
(ctime_ns détecte le changement), et refus d’une occurrence automatique reportée
entre sélection et exécution. Les chiffres 68/89,26 % ci-dessus incluent ces tests.

## Mise à jour de clôture du développement Phase 2 — 2026-11-30

Les bilans chiffrés et états « Phase 2 non clôturée » ci-dessus sont historiques.
La recette consolidée v0.2.0, sa matrice de preuves et ses limites sont dans
[`RECETTE_PHASE2.md`](RECETTE_PHASE2.md) : 216 tests backend, 87,78 % de couverture,
44 tests frontend, migration 0013 sans dérive, lint/typage/build et audits de
paquets réussis. Développement Phase 2 **FAIT PC/mock**, pas une validation matérielle.
J3 sur appareil, compatibilité Android native, canaux réels, RAM/CPU et stabilité
restent **REPORTÉS** ; Phase 3 prochaine. Cette entrée ne supprime aucune preuve
historique et n'atteste ni navigateur physique ni commande runit réelle.
