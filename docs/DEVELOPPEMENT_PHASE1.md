# Phase 1 — lancement local et périmètre réel

## Lancement (PC, pas sur le téléphone de production)

Depuis `backend/`, après installation `pip install -e '.[dev]'` :

1. Définir `PHONENAS_DATABASE_URL` si nécessaire (SQLite par défaut).
2. Sur base existante : arrêter le backend et sauvegarder la base avant migration.
3. `alembic upgrade head` — jamais de création de schéma automatique dans l’API.
4. `python -m app.bootstrap` — saisie locale masquée, mot de passe ≥12 caractères,
   refus si un compte existe déjà. Aucun mot de passe par défaut.
5. `uvicorn app.main:app --host 127.0.0.1 --port 8000 --workers 1`
6. Depuis `frontend/` : `npm ci && npm run dev` (proxy API Vite existant).

En production : `PHONENAS_ENV=production`, secret aléatoire stable
`PHONENAS_SECRET_KEY` d’au moins 32 caractères, HTTPS obligatoire (cookie Secure).
Ne pas mettre ces valeurs dans Git. Un seul worker à ce stade (collecteur et
limiteur en mémoire). Pas d’exposition Internet ni déploiement automatique.

## Disponible

- Login Argon2id (hachages hors boucle async, concurrence de vérification bornée à 2).
- Access JWT HS256 15 minutes par défaut ; refresh cookie HttpOnly/SameSite Strict,
  haché en base et rotatif par comparaison/mise à jour atomique.
- Vérification en base à chaque accès : compte actif, session non révoquée et valide.
- Logout révoque **toutes** les sessions du compte ; audit login/logout/bootstrap.
- Limitation après 5 échecs par compte ou IP pendant 15 minutes ; mémoire bornée.
- Vue d’ensemble protégée, export CSV numérique, historique brut limité à 24 h,
  SSE authentifié par header Bearer (flux de 30 s maximum avant reconnexion).
- Collecte 5 s, lots 30 s, purge brut >24 h, tampon de reprise borné.
- Interface connexion, cartes, historique CPU 1 h/24 h, export, polling 5 s.
  Token en mémoire uniquement, jamais localStorage ni URL.

## Non terminé (ne pas assimiler ce lot à J2)

- UI : consommation SSE et refresh automatique, graphiques complets/zoom,
  traduction des nouvelles chaînes, thème clair, tests composants métier.
- Métriques : thermique/batterie Android, réseau/fréquences CPU, services runit,
  détection des chutes de services et notification Telegram anti-spam.
- Stockage : agrégats 1 min/1 h/1 jour et rétention longue ; schéma actuel snapshot
  JSON au lieu du schéma normalisé `metric_key/value` du cahier §11.1 (écart
  temporaire à migrer avant clôture Phase 1).
- Auth : gestion des comptes/rôles dans l’interface, rate limit persistant et tests
  de concurrence/charge ; limiter actuel réinitialisé au redémarrage et par worker.
  Les opérations d’administration doivent dépendre de `require_admin`, pas seulement
  de `current_user`. Aucune opération d’administration n’est encore exposée.
- Audit : enrichir IP/cible et journalisation structurée sans secrets. Erreurs de
  persistance actuellement reprises en mémoire : indicateur de dégradation requis.
- Mesures performance, audit des dépendances, tests sécurité/E2E et validation Pixel.

Un timeout de lecture fichier ne tue pas le thread sous-jacent. Ne pas configurer
le stockage sur un montage distant. En cas de panne longue de base, les échantillons
les plus anciens sont perdus lorsque le tampon atteint sa limite. Les snapshots
réussis ne doivent pas être considérés persistés avant validation du lot en base.

## Mise à jour après validation PC/Pixel mock

Le rapport `VALIDATION_PC_PIXEL_MOCK.md` fait foi pour le dernier état testé.
Le client utilise désormais SSE (pas polling) et renouvelle sur 401 ; batterie,
thermique et état runit sont raccordés, alerte température Telegram avec cooldown
ajoutée. Les mentions d’absence ci-dessus décrivent le lot précédent et sont
conservées pour historique. Restent notamment agrégats, métriques réseau, gestion
comptes, détection des chutes et tests E2E/matériel. La liste des services est vide
par défaut et la configuration Telegram désactivée sans secrets d’environnement.

## Actualisation : historique long et comptes

Appliquer `alembic upgrade head` avant démarrage (schéma actuel **0003**).
Les métriques normalisées et agrégats pondérés sont stockés transactionnellement,
avec purge 24 h / 14 j / 365 j et conservation journalière. Les snapshots JSON
bruts restent présents pour les vues 24 h ; aucune migration destructive/backfill.
Les fenêtres 7 et 30 jours utilisent les moyennes minute et heure respectivement.
Le graphe ne montre pas encore les enveloppes min/max ni un zoom libre.

La section comptes du dashboard apparaît uniquement aux admins ; le serveur
impose indépendamment le RBAC sur `GET/POST /api/v1/users` et
`PATCH /api/v1/users/{id}`. Désactiver/rétrograder son propre compte admin est
refusé. Toute modification d’un compte révoque ses sessions ; les mutations sont
sérialisées **dans un seul processus** et revalident le rôle courant de l’acteur.
Ne pas utiliser plusieurs workers ni plusieurs instances sur cette base.

Réseau : compteurs `/proc/net/dev` et deltas monotones (pas de ping ni de cible
arbitraire), fréquences CPU via sysfs. Données non disponibles sur Android restent
`None` ; leur présence sur le téléphone n’est pas présumée.

## Actualisation : recette monitoring et démarrage Phase 2

Schéma actuel **0004**, à appliquer par Alembic. `/api/v1/services` fournit état,
PID/durée, fraîcheur ; `/services/events` donne les transitions persistées. Une
source inconnue ne déclenche pas de faux down ; seuls les changements connus
sont enregistrés (visibles après le lot, typiquement 30 s). La bannière d'état
courant vient du dernier échantillon. Le graphe multi-métriques dispose de zoom
clavier et réinitialisation sur les fenêtres 1 h/24 h/7 j/30 j.

Audit consultable uniquement par admin (`/api/v1/audit`, filtres action/status et
pagination par id). IP issue de la connexion, jamais d'un header arbitraire du
client ; le déploiement derrière proxy doit être configuré pour ne faire confiance
qu'au proxy local. Score explicable sur CPU/mémoire/disque/température disponibles,
aucune composante absente assimilée à zéro. Il ne constitue pas un diagnostic
médical du matériel ni une garantie de disponibilité.

Les lectures complémentaires exposent MemFree/charge moyenne, volumes locaux
configurés, signal Wi-Fi proc et sonde TCP facultative. Cette sonde est désactivée
sans hôte configuré ; les tests réseau utilisent des connexions mockées. Le seuil
de température peut nécessiter une durée continue ; une mesure absente réinitialise
cette durée. Pas de livraison Telegram réelle testée.

Le premier lot Phase 2 (actions services) est décrit dans
`ADMINISTRATION_SERVICES.md`. Aucun auto-redémarrage, nettoyage ou planificateur
n'est encore activé. Les raffinements UI/i18n/accessibilité et la recette dans
un vrai navigateur restent à finaliser en stabilisation ; le parcours actuel est
testé en jsdom avec réseau mocké.

## Actualisation maintenance Phase 2

Schéma courant **0006** (profils et tâches), documentation principale :
`MAINTENANCE_PHASE2.md`. Collecteur et planificateur sont intégrés au lifespan
API mono-worker. Les anciennes unités runit séparées ne doivent pas être activées.
Le module `app.scheduler` existe désormais comme bibliothèque/boucle intégrée,
mais pas comme entrée autonome `python -m app.scheduler` de production.
Tous les flags d’exécution et racines/sources restent off/vides par défaut.
