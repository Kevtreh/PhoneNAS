# Phase 2 — maintenance, logs et planification

État du 2026-11-30 : lot implémenté et testé PC/mock, **Phase 2 encore PARTIELLE**.
Les phases 3 (NAS) et 4 (sécurité avancée) ne sont pas commencées par ce lot.
Aucun effet sur un téléphone ou service de production. Pas de nouveau package :
APScheduler était déjà déclaré, import tiers non typé isolé dans l’adaptateur cron.

## Lancer sur PC

1. Installer les dépendances et lancer `python3 scripts/validate.py` à la racine.
2. Sauvegarder toute base existante, puis dans `backend/`, `alembic upgrade head`
   (**0006**). Le démarrage ne crée jamais les tables automatiquement.
3. Bootstrap local si base neuve ; démarrer l’API avec un seul worker et le front
   via Vite. Voir `DEVELOPPEMENT_PHASE1.md` pour la connexion et HTTPS en production.
4. Les nouveaux panneaux apparaissent dans le dashboard. Maintenance est réservée
   aux opérateurs/admins ; création/modification des tâches réservée aux admins.

Les migrations 0005/0006 sont additives : profils prédéfinis et tables de tâches.
Retour arrière de schéma : restaurer une sauvegarde cohérente pré-migration, pas de
downgrade destructif. Les coches PC/mock ne remplacent pas une recette Android.

## Nettoyage avec aperçu

Configuration locale, **aucun chemin reçu de l’API** :

- `PHONENAS_CLEANUP_ROOTS` est un dictionnaire JSON label → répertoire absolu dédié.
  Aucun répertoire n’est prérempli. Ne jamais viser une racine de fichiers NAS,
  le home complet, des secrets, une base, un montage distant ou la production.
- `PHONENAS_CLEANUP_ENABLED=false` par défaut : aperçu autorisé, suppression refusée.
  Ne l’activer qu’après accord dédié pour les données concernées.
- `POST /api/v1/maintenance/cleanup/preview` : `{ "root": "label", "min_age_hours": 24 }`.
  Retourne fichiers/taille, avertissement irréversible et capacité valable 120 s.
- `POST /api/v1/maintenance/cleanup/execute` : `{ "token": "…", "confirm": true }`.
  Ne jamais mettre cette capacité dans une URL ou un journal. Stockage serveur
  haché, lié au compte, 32 aperçus maximum, usage unique après audit préalable.

Garde-fous : ouverture par descripteurs, O_NOFOLLOW sur chaque composant, racine
possédée par le compte et non inscriptible groupe/autres, refus du home et de `/`,
fichiers réguliers uniquement, liens symboliques/hardlinks exclus, vérification
identité/taille/mtime_ns/ctime_ns et identité de racine depuis l’aperçu. Pas de récursion.
Extensions `.tmp`, `.cache`, `.log`, âge ≥1 h, plafond 5000 entrées parcourues,
1000 candidats et 128 Mio par aperçu. Une limite dépassée fait refuser l’aperçu.

L’audit `requested` est commité **avant** suppression : panne d’audit = aucun effet.
Un changement détecté avant la première suppression refuse le lot. Une panne en
cours renvoie `partial` et le nombre effectivement supprimé. Le jeton ne permet
jamais de rejouer le lot ; refaire un aperçu pour savoir ce qui reste.

**Limites** : suppression définitive, pas de corbeille ni rollback de fichier ;
les préconditions sont des contrôles de sécurité, pas une transaction POSIX de
suppression. Un processus hostile ayant le même UID et les droits sur ces
répertoires n’est pas isolé par ce mécanisme (course stat/unlink possible). Les
opérations restent relatives au FD, sans suivre un symlink sortant. Dédié à des
répertoires locaux non exposés aux écritures NAS/non fiables. Suppression synchrone
bornée pour éviter qu’un thread continue après annulation du verrou ; aucune
promesse de latence sur stockage lent/distant. Couverture récursive et politiques
fines de nettoyage/rotation restent à construire : FR-C01/C02 non clôturées.

## Logs structurés, sans secrets

`PHONENAS_SERVICE_LOG_PATHS` : dictionnaire local label → fichier JSON-lines.
Vide par défaut, pas d’activation d’un producteur de logs ni de rotation implicite.
Le fichier doit être régulier, appartenir au compte, sans symlink/hardlink ;
parents ouverts par descripteurs comme ci-dessus. Pas de chemin arbitraire client.

- `GET /api/v1/service-logs` : noms des sources autorisées, jamais leurs chemins.
- `GET /api/v1/service-logs/{name}?q=…` : snapshot filtré.
- `GET /api/v1/service-logs/{name}/stream?q=…` : SSE, 6 snapshots espacés de 2 s,
  reconnexion client ; Bearer en header, jamais en URL. Chaque snapshot remplace
  la vue précédente, il ne faut pas additionner les lignes identiques.

Tail limité aux 64 derniers Kio, 200 entrées, lignes ≤8192 octets. **Seuls** ts ISO,
level, action et status issus d’ensembles fermés sont transmis. Messages libres,
URLs, paramètres, tokens et champs supplémentaires ne sont pas affichés. Lignes
brutes/non conformes ignorées. Le filtre agit sur level/action/status. Ce n’est
pas un outil de redaction universelle de logs arbitraires : FR-B03 reste PARTIEL
pour les services n’émettant pas ce format. Les tests n’exposent aucun message brut.

## Profils d’énergie applicatifs

La migration crée performance (5 s), balanced (10 s, actif), eco (30 s, tâches
lourdes suspendues). Ces valeurs concernent **la cadence de PhoneNAS**, jamais
les fréquences Android ni des services réseau. Réglages personnalisables : cadence
5–60 s, pause des tâches lourdes, seuil thermique 40–90 °C.

`GET /api/v1/maintenance/power`, `PUT /power/{name}` et `POST /power/{name}/activate`
(dans le même préfixe maintenance). Modifications opérateur/admin, audit dans la
même transaction, cache mis à jour après commit, état rechargé au démarrage. Une
seule instance/worker supportée. Le collecteur écrit par lots avec cible 30 s,
à l’échantillonnage suivant ; une cadence 60 s ne garantit pas un flush à 30 s.

Nettoyage/purge refusés quand le profil suspend le lourd ou qu’une température
connue atteint le seuil. Garde au lancement, pas préemption d’une requête SQLite
ou d’une suppression déjà en cours. Capteur absent : état inconnu, pas zéro, et
**aucune garantie thermique** ; la pause manuelle reste disponible. FR-C07 reste
PARTIEL tant que l’ensemble des futurs travaux lourds n’est pas couvert.

## Planificateur intégré

`PHONENAS_MAINTENANCE_JOBS_ENABLED=false` par défaut. Même si une définition est
activée, aucune exécution ne part avec ce flag off. Pas de daemon supplémentaire,
ni d’activation de runit : boucle dans le lifespan API, arrêt/cancellation testés.

- Définitions : `GET/POST /api/v1/maintenance/tasks`, `PUT /tasks/{id}`.
- Manuel : `POST /tasks/{id}/run` (opérateur/admin).
- Historique : `GET /tasks/runs/history` (100 derniers), état `/tasks/status`.
- Création/modification : admin uniquement, 32 définitions maximum, noms uniques.
- Cron à 5 champs, **UTC**, pas de commande ou paramètre libre. Interface crée les
  tâches désactivées ; activation distincte avec confirmation, et flag global local.
- Actions fermées : `metrics.purge` (rétention existante, suppression irréversible
  des métriques expirées), `power.performance`, `power.balanced`, `power.eco`.
- Une exécution par tâche et minute au maximum, contrôle basé sur l’historique
  persistant ; un seul travail/modification planificateur à la fois. Propriétaire
  doit rester admin actif, acteur manuel opérateur/admin actif.
- Intention/historique et prochaine date commités avant l’effet. Redémarrage après
  ce commit peut perdre une occurrence : pas de garantie exactly-once/catch-up.
  Une occurrence reportée après sélection est revérifiée avant exécution. Un job dû est vérifié toutes les 15 s, au plus 4 par tick ; pas de boucle serrée.
- Résultats ok/failed/cancelled, sans détail d’exception ni secret. Une panne de
  finalisation peut laisser requested (résultat incertain). Les effets externes
  ne sont pas transactionnels avec l’historique. Pas de support multi-instance.

Purge protégée par le garde lourd ; jamais de VACUUM/ANALYZE implicite, backup,
redémarrage de service ou nettoyage fichiers automatique dans ce catalogue. La
purge applique 24 h/14 j/365 j/illimité ; sauvegarder avant d’activer une maintenance
sur une base existante. Définition activée = accord durable sur ces effets, ne pas
le faire sur la production sans créneau et autorisation spécifiques.

## Écarts/restes avant Phases 3 et 4

Phase 2 toujours PARTIELLE : rotation/rétention automatique des logs, logs de
services arbitraires sûrs, auto-réparation et compteur durable associé, VACUUM/
ANALYZE, mode maintenance avec sauvegarde, moteur règles complet et autres canaux
(e-mail/ntfy/SMS) restent à construire. Ces exigences ne sont ni cochées par mock
vide ni abandonnées. Pas de NAS, WebDAV, liens de partage, 2FA, exposition ou VPN
implémentés par ce lot. Compatibilité matérielle toujours explicitement reportée.

## Règles et notifications (FR-D01 à FR-D04, lot API)

Migration additive `0007` : sauvegarder la base avant `alembic upgrade head`.
Retour arrière du schéma : restauration de la sauvegarde, pas de downgrade destructif.
Aucune nouvelle dépendance ou service permanent.

API authentifiée `/api/v1/alerts` : lecture des épisodes, `/rules`, `/deliveries`
et `/channels` ; création POST et remplacement PUT `/rules/{id}` réservés
aux administrateurs (POST de création sur `/rules`). POST `/{id}/ack` et
`/{id}/resolve` pour opérateur/admin. Catalogue d'opérateurs fermé
`gt/ge/lt/le/eq/ne`, métrique `provider.key`, seuil fini, durée 0–86400 s,
cooldown 60–86400 s et silence UTC facultatif, y compris traversée de minuit.
32 règles maximum ; édition = nouvelle version et clôture de l'épisode précédent.
Les règles sont désactivées par défaut. Le propriétaire doit rester admin actif.

Exemple de corps JSON de création (ne déclenche pas de notification) :

```json
{"name":"temperature","metric_key":"battery.temperature_c","operator":"ge","threshold":60,"duration_s":60,"cooldown_s":900,"severity":"critical","channels":[],"enabled":false}
```

Vérifier la clé réellement publiée par `/api/v1/monitoring/overview` avant activation.
Les anciens paramètres d'alerte température ne déclenchent plus d'envoi direct :
créer explicitement une règle. `/monitoring/alert-status` indique cette transition.
Les métriques absentes/non finies et les trous de collecte réinitialisent la durée,
mais ne résolvent pas artificiellement une alerte active. Le retour à la normale
clôture aussi un épisode acquitté ; acquitter suspend les envois de cet épisode.

Telegram et ntfy : destinations exclusivement en environnement, jamais par API.
`PHONENAS_NOTIFICATIONS_ENABLED=false` reste la valeur de sécurité. Activer ce
flag et une règle constitue un opt-in réseau, **non effectué dans cette session**.
ntfy exige une URL HTTPS avec topic sans credentials/query/fragment ; aucun suivi
de redirection, aucun proxy d'environnement. Les messages n'incluent que l'ID de
l'alerte, pas de métriques ni de secrets. Les journaux HTTP détaillés sont supprimés
pour éviter de révéler le token Telegram contenu dans son URL.

Outbox limitée à 128 intentions pending/sending, traitement par 8 toutes les 15 s,
timeout HTTP 5 s/global 6 s. État `sending` commité avant le réseau, puis résultat
sanitisé ; après crash un envoi de plus de 120 s devient `unknown`, sans replay
automatique. Cooldown persistant compté dès la mise en file, y compris si l'envoi
échoue. Pas de garantie exactly-once : un destinataire peut recevoir un message
alors que l'issue locale reste inconnue. Compte/règle/épisode/silence/fraîcheur sont
revérifiés avant réservation ; un acquittement concurrent après réservation ne peut
pas rappeler un paquet réseau. Déploiement mono-worker requis. Audit des règles et
transitions manuelles/ouverture ; résultats d'envoi consultables dans l'outbox,
non dupliqués dans l'audit. Rétention de ces tables et interface graphique dédiée
restent à implémenter ; FR-D complet reste PARTIEL (autres canaux/escalade notamment).

Preuves : tests de durée, six comparateurs, absence/NaN/gaps/replay, rollback
transactionnel, acquittement/résolution, changement de propriétaire/version, RBAC,
silence traversant minuit, cooldown durable, réservation avant HTTP, échec et crash,
Telegram/ntfy mockés, refus des redirections et absence de secrets dans les logs.
Aucune validation Android ou livraison externe réelle.

### Écarts au cahier restant ouverts

- FR-D01 : moteur API implémenté/testé, écran de gestion absent ; PARTIEL au niveau produit.
- FR-D02 : Telegram/ntfy implémentés et mockés ; e-mail et SMS non implémentés,
  livraison matérielle/externe REPORTÉE. Aucun canal Must abandonné.
- FR-D03 : sévérité et transitions API implémentées/testées ; UI absente.
- FR-D04 : cooldown et déduplication par épisode/canal ; pas encore de regroupement
  multi-alertes ni d'hystérésis configurable. PARTIEL.
- FR-D06 : silence UTC appliqué aussi aux critiques dans ce lot (option de sécurité
  conservatrice), exception critique du cahier non implémentée. PARTIEL.
- FR-D07/08 : historique JSON paginé disponible, mais page avec filtres et bouton
  test d'envoi absents. Pas de pré-règles activées automatiquement.

## Mise à jour — lot de finalisation 2026-11-30

Les limites du lot initial ci-dessus sont conservées comme historique ; les points
suivants les remplacent pour le code actuel.

### Alertes

- Dashboard : formulaire admin création/édition (désactivé par défaut), confirmation
  avant activation ; historique avec filtres état/sévérité et pagination ; opérateur
  acquittement/résolution (confirmation pour résolution), lecteur sans mutation.
- Migration additive `0008` : `hysteresis` = 0 pour les règles existantes.
  Pour ge/gt, le seuil de retour à la normale est diminué de l'hystérésis ; pour
  le/lt il est augmenté. La frontière conserve le comparateur choisi. Une valeur
  dans la bande ne déclenche pas un nouvel épisode ; un épisode actif y demeure.
  Hystérésis non nulle refusée pour eq/ne. Valeurs absentes = toujours inconnues.
- Anti-spam : déduplication, cooldown durable et regroupement des intentions
  éligibles par canal dans un tick (8 maximum, pas de fenêtre supplémentaire).
  Chaque intention conserve son résultat ; une notification peut contenir plusieurs
  IDs. Ce n'est pas une agrégation statistique ni une garantie exactly-once.
- Critiques : ignorent désormais les plages de silence UTC (FR-D06).
- E-mail : bibliothèque standard, SMTP TLS implicite uniquement (port 465 par défaut),
  validation de certificat/nom, pas de fallback en clair, un destinataire validé,
  aucun debug SMTP. Variables `PHONENAS_SMTP_HOST/PORT/USERNAME/PASSWORD/FROM/TO`.
- SMS : commande fermée `termux-sms-send -n <numéro E.164> <message>`, sans shell,
  stdout/stderr supprimés, timeout 4 s et processus récolté. Variable
  `PHONENAS_SMS_TO` ; APK Termux:API et permission nécessaires, coûts opérateur possibles.
- Les quatre canaux restent soumis au flag global off et aux règles off par défaut.
  Paramètres/destinations non exposés par l'API. Les tests SMTP/SMS sont simulés.
  SMTP est exécuté dans un thread stdlib : l'annulation du worker ne peut pas rappeler
  un envoi déjà commencé ; résultat local inconnu, jamais de replay automatique.
  Les timeouts de transport peuvent correspondre à une livraison distante effective.

### Rotation/rétention des logs PhoneNAS — FR-C02

`PHONENAS_MANAGED_LOG_DIRECTORY` vide par défaut. Configurer uniquement un répertoire
local dédié privé précréé (0700), jamais un dossier NAS/de production. Fichiers 0600,
parents ouverts avec O_NOFOLLOW. Le journal est `phonenas.log`, les archives portent
un nom fermé `phonenas.<timestamp>.<aléatoire>.log`. Un seul processus écrivain.

`PHONENAS_MANAGED_LOG_MAX_BYTES` (1 Kio–16 Mio, défaut 1 Mio),
`PHONENAS_MANAGED_LOG_BACKUPS` (1–30, défaut 7),
`PHONENAS_MANAGED_LOG_RETENTION_DAYS` (1–365, défaut 30).
Rotation à la taille, purge au démarrage/rotation selon âge **et** nombre conservé.
Planifier l'action fermée `logs.rotate` pour une purge régulière même à faible trafic.
Le scheduler conserve ses flags off, compte admin propriétaire revérifié, garde
thermique, pré-audit et historique. L'UI maintenance propose cette action.

**Activer le répertoire vaut autorisation de purge irréversible des seules archives
PhoneNAS correspondantes ; sauvegarder avant activation. Aucun répertoire réel n'a
été activé ici.** Les logs tiers du tail ne sont jamais renommés/supprimés par ce
mécanisme. Symlinks/hardlinks/fichiers non privés refusés, scan 5000 entrées maximum.
Fail closed sans réimprimer une exception ou le message original. Courses possibles
avec un autre processus malveillant du même UID : pas de sandbox POSIX indépendante.

Le format écrit n'évalue jamais message/args/exc_info : uniquement timestamp,
niveau fermé, action `app.event`, statut ok/failed. Il fournit un signal applicatif
sans secrets, pas un diagnostic textuel complet. Pour le voir dans l'UI logs,
configurer explicitement `PHONENAS_SERVICE_LOG_PATHS` vers ce fichier ; ne pas ajouter
ce chemin aux racines cleanup. L'audit détaillé reste dans la base.

### Maintenance SQLite — FR-C05

Action nommée `database.optimize`, disponible dans l'UI et le scheduler.
`PRAGMA optimize` est un littéral fixe exécuté par SQLAlchemy (nécessaire car pas
un CRUD ORM), jamais de SQL/chemin fourni par le client. Garde thermique, compte,
budget une fois/minute, pré-audit/historique identiques aux autres tâches.
Watchdog 15 s, busy_timeout SQLite 5 s ; aucune réécriture VACUUM de toute la base.
La purge des métriques reste l'action séparée `metrics.purge`, selon les rétentions
existantes ; agrégats journaliers non supprimés. Sauvegarder avant maintenance.

### État de sortie honnête

FR-D01/D03/D07 : implémentés et testés PC/mock, UI incluse ;
FR-D02 : quatre adaptateurs implémentés/testés mock, livraison réelle REPORTÉE ;
FR-D04 : hystérésis, cooldown, déduplication et regroupement borné implémentés ;
FR-D06 : silence avec exception critique implémenté.
FR-C02 : rotation/rétention des logs propres implémentée/testée, logs tiers hors
périmètre de cette rotation ; FR-B03 reste PARTIEL pour les messages tiers complets.
FR-C05 : purge et optimisation SQLite implémentées/testées PC.

La Phase 2 n'est pas clôturée : notamment profils workers/services actifs (FR-C03),
nettoyage plus général que le sous-ensemble plat autorisé (FR-C01), logs tiers
complets sûrs (FR-B03). Auto-réparation, mode maintenance avec sauvegarde, règles
actionnables et test d'envoi UI restent ouverts également. Ces éléments ne sont
pas des tests matériels reportés : ce sont des fonctionnalités restant à coder.
L'ordre imposé interdit de déclarer la Phase 3 commencée avant cette recette.
