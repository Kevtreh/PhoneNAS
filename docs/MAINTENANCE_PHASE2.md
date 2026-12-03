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

## Mise à jour — nettoyage récursif et ressources des profils (2026-11-30)

Les limitations FR-C01/FR-C03 du bilan précédent ci-dessus sont historiques.
Ce lot implémente les extensions suivantes, sans les activer sur une machine réelle.

### Nettoyage général de racines dédiées — FR-C01

La requête `/maintenance/cleanup/preview` accepte `recursive` (false par défaut).
L'UI expose cette case et invalide l'aperçu lorsqu'elle change. Les noms de racines
restent configurés uniquement côté serveur, jamais de chemin envoyé par le client.

`PHONENAS_CLEANUP_ROOT_TYPES` est une map JSON des labels vers :
- `selective` (défaut compatible) : fichiers .tmp/.cache/.log ;
- `cache` ou `temporary` : **tous les fichiers réguliers anciens** de cette racine ;
- `logs` : .log, .log.N, .log.gz, .log.N.gz (N numérique).

Les racines cache/temp doivent être des répertoires **jetables dédiés**, jamais HOME,
le dépôt, un NAS, un répertoire applicatif complet ou des sauvegardes. Le type de
sélection est affiché dans l'UI ; l'aperçu liste les chemins relatifs et volumes.
Tout changement de chemin/type après aperçu fait refuser son exécution.
L'activation du flag cleanup seule n'entraîne aucune suppression automatique.

Parcours récursif openat/O_NOFOLLOW, 8 niveaux/256 dossiers/5000 entrées maximum ;
aperçu entier refusé au dépassement, pas de sélection partielle cachée. Au plus
1000 fichiers et 128 Mio ; âge minimum 1–8760 h. Liens symboliques/hardlinks et
fichiers d'un autre propriétaire exclus. Sous-dossiers non privés ou autres systèmes
de fichiers refusés. Aucun répertoire supprimé, même vide. Les volumes distants
ou montages bind ne sont pas pris en charge (même st_dev ne prouve pas l'absence
d'un bind mount) : n'en configurer aucun.

Les empreintes fichier (inode/device/taille/mtime/ctime) et celles des parents
(device/inode) sont capturées dans le plan serveur. Tous les candidats sont
prévalidés avant le premier unlink, puis revérifiés juste avant leur suppression.
Un parent remplacé ou devenu symlink provoque un refus. Les FDs sont fermés même
en cas d'erreur. Race résiduelle avec un processus hostile du même UID : une chaîne
de FDs ne constitue pas un confinement contre le propriétaire capable de renommer
les répertoires pendant l'opération. Les erreurs après premier unlink donnent
`partial`, jamais un succès inventé. Suppression définitive, sans restauration.

Capacités 120 s après scan, liées au compte, usage unique et 32 aperçus maximum ;
RBAC revérifié, garde thermique et audit préalable/final conservés. Tests uniquement
sur répertoires temporaires. Aucun fichier du téléphone/dépôt/production supprimé.

### Ressources des profils — FR-C03

Migration additive `0009` : `workers`, `service_states`, `version`.
Workers initiaux performance=8, balanced=4, eco=1 ; états services vides (aucun effet).
Sauvegarder avant upgrade ; rollback schéma par restauration uniquement.

`workers` (1–8) limite les providers simultanés via un sémaphore par cycle.
L'intervalle et les timeouts isolés restent applicables ; la cadence réelle inclut
le temps de collecte, notamment à un worker. Ce ne sont **pas** des processus
Uvicorn : le déploiement API reste mono-worker. Un cycle déjà commencé termine
avec sa limite initiale, le suivant utilise le nouveau profil.

`service_states` est une map de noms de la liste blanche serveur vers `up`/`down`.
Édition via PUT `/maintenance/power/{profil}`, lecture dans les profils.
L'UI propose uniquement les noms du catalogue authentifié `/power/catalog`.
Chaque édition/activation incrémente la version. Un retrait de liste blanche
n'empêche pas de lire le profil ; il interdit d'appliquer sa politique obsolète.

**Activation en deux temps par sécurité :** activer le profil change seulement les
réglages internes ; ni démarrage de PhoneNAS ni tâche cron de profil ne modifient
les services. Depuis le profil actif, GET `/power/{profil}/services` fournit un
aperçu des états actuels/souhaités et de la version. Appliquer ensuite **un seul
service à la fois** via POST `/power/{profil}/services/{nom}` avec :

```json
{"version":2,"expected_state":"up","confirm":true}
```

Le service doit appartenir à la politique et à la liste blanche, le profil rester
actif/à la même version et l'acteur actif opérateur/admin. État inconnu/changé =
refus 409, y compris relecture sous le verrou commun aux actions manuelles.
Flag actions off = 403. L'UI requiert une confirmation par service, puis efface
l'aperçu pour empêcher sa réutilisation involontaire. La commande et son audit
passent par ServiceActions existant (argv fermé sv, timeout, compteur durable
partagé de 3 mutations/10 min). Aucun batch de plusieurs mutations.

Retour arrière : action inverse explicite dans le panneau Services, après
vérification de l'état ; elle reste soumise aux mêmes permissions/budget et n'est
pas garantie immédiatement si ce budget est épuisé. Un état final inconnu impose
une inspection avant retry, pas une compensation automatique aveugle. Les tests
simulent start/stop et ce retour arrière sans lancer sv ni intervenir sur Termux.

### État actualisé

FR-C01 : nettoyage cache/temp/logs de racines dédiées, aperçu et suppression,
récursivité bornée et UI implémentés/testés PC. Limites de sécurité ci-dessus,
pas un nettoyeur universel Android ; essais matériels REPORTÉS.
FR-C03 : intervalle/concurrence/états services personnalisables, application
explicite et garde thermique implémentés/testés PC/mock ; effets Android REPORTÉS.
FR-B03 reste PARTIEL (pas de texte libre de logs tiers exposé sans schéma sûr).
Auto-réparation, mode maintenance avec sauvegarde, règles actionnables et test
d'envoi depuis l'UI restent ouverts. Phase 2 EN COURS, Phase 3 non ouverte.

## Mise à jour — auto-réparation des services FR-B05 (2026-11-30)

Migration additive `0010` : politiques de réparation, aucune politique précréée
ni commande exécutée. Sauvegarder avant upgrade. Schéma : rollback par restauration
de la sauvegarde pré-migration, pas de downgrade destructif.

### Activation et droits

Trois autorisations simultanées sont requises :
1. `PHONENAS_AUTO_REPAIR_ENABLED=true` (false par défaut) ;
2. `PHONENAS_SERVICE_ACTIONS_ENABLED=true` (false par défaut) ;
3. une politique `enabled=true` enregistrée par un admin encore actif.

Le service doit rester dans **les deux** listes `MANAGED_SERVICES` et
`SUPERVISED_SERVICES`. L'UI affiche les deux flags (non modifiables par navigateur),
le catalogue commun et l'état/résultat des politiques. Admin : création/édition,
activation avec confirmation, désactivation ; lecteur/opérateur : consultation
uniquement. Huit politiques maximum. Une politique retirée du catalogue peut
toujours être désactivée, puis supprimée explicitement avec sa version et
confirmation ; l'audit est conservé. Cela libère un emplacement sans changer de service.

API authentifiée : GET `/api/v1/auto-repair`, PUT `/{service}` :

```json
{"enabled":false,"down_duration_s":30}
```

DELETE `/{service}` exige une politique désactivée et un corps
`{"version":2,"confirm":true}`. Édition = adoption par l'admin éditeur, version
incrémentée et durée d'arrêt réinitialisée. Enregistrer une politique ne lance
aucune commande immédiatement.

### Déclenchement et garde-fous

La boucle scheduler déjà intégrée vérifie les politiques après les tâches cron,
toutes les 15 secondes plus le temps de traitement. Le flag cron n'est **pas** un
interrupteur de réparation : les deux flags d'exécution sont indépendants.
Aucun nouveau daemon/processus permanent, aucune nouvelle dépendance.

Seul le dernier snapshot du collecteur est utilisé : timestamp UTC frais
(maximum max(30 s, 3 × cadence)), jamais futur/pré-activation/rejoué.
Il faut observer `services.<nom> = down` pendant 10–3600 s continus (défaut 30).
Une donnée inconnue/up ou un trou supérieur à max(30 s, 3 × cadence) réinitialise
la durée ; inconnu ne vaut pas service arrêté. Un succès nécessite aussi un état
`up` confirmé par `sv status`, puis une nouvelle panne doit attendre une nouvelle
durée complète.

Un profil actif définissant intentionnellement le service `down` suspend la
réparation (`profile_suppressed`). Plusieurs profils actifs incohérents la
suspendent aussi. Un arrêt manuel hors de cette politique peut, lui, déclencher
la réparation : désactiver celle-ci avant un arrêt volontaire prolongé.

Le redémarrage passe **uniquement** par le moteur ServiceActions existant : commande
fixe `sv -w 1 restart <nom autorisé>`, aucun shell. État `down` revérifié sous le
verrou commun aux actions manuelles, puis propriétaire admin, politique/version,
liste blanche et profil revérifiés avant le pré-audit durable.
Le compteur **durable** de trois mutations maximum par service en dix minutes est
partagé entre actions manuelles, profils et réparation. Un échec confirmé compte
comme tentative ; redémarrer PhoneNAS ne réinitialise pas ce budget. Après refus
pour budget, attente conservatrice supplémentaire de 600 s avant une nouvelle
évaluation d'exécution (sans marteler audit/commandes à chaque tick).

Échantillon et intention de réparation sont commités **avant** l'effet. Une annulation
laisse une issue `unknown`, sans replay de cet échantillon. Le worker suivant peut
traiter un nouveau snapshot, sous les mêmes limites ; pas de garantie exactly-once.
Les contrôles et l'effet système ne sont pas une transaction atomique : une mutation
concurrente après le dernier contrôle ne peut pas être rappelée. Mono-worker requis.
Les durées/timeouts du moteur existant sont conservés. Un service ne confirmant pas
`up` produit `failed`, jamais un succès supposé. Aucun message d'exception ou sortie
de commande brute n'est enregistré/réémis.

### Audit, retour arrière et preuves

Audit de création/édition/suppression, intention/résultat de réparation et audit
ServiceActions demandé/résultat. Dernier état et résultat visibles dans le panneau ;
pas encore de rétention automatique supplémentaire de ces audits/politiques.
L'écriture de suivi d'état se fait au plus à chaque nouveau snapshot traité ;
flags off = aucune lecture/écriture de réparation et aucune commande.

Retour sécurité : désactiver la politique ou le flag global ; cela arrête les
**futures** tentatives, pas un redémarrage déjà lancé. Un redémarrage ne restaure
pas la mémoire/les requêtes du service : pas de rollback de ses effets internes.
Ne pas activer sur un service de production sans sauvegarde/recette dédiées.
Aucune activation réelle dans ce lot, tests exécutés avec runner simulé uniquement.

Preuves PC/mock : flags off, durée continue, unknown/gap/stale/future/replay, reprise
après succès, trois échecs puis budget durable après remplacement du moteur,
révocation compte/rôle/catalogue/politique en cours de contrôle, profil arrêté
intentionnellement, annulation et audit indisponible sans commande, limite huit,
suppression confirmée/versionnée, UI RBAC et confirmation.

**FR-B05 FAIT PC/mock**, validation Android/effets réels REPORTÉE. Phase 2 toujours
EN COURS : logs tiers sûrs FR-B03 PARTIEL, mode maintenance/sauvegarde FR-C08 et
règles actionnables/test UI FR-D05/D08 non implémentés. Phase 3 non ouverte.

## Mise à jour — mode maintenance FR-C08 (2026-11-30)

Migration additive `0011` : singleton maintenance désactivé/version 0 ; aucun fichier
créé, aucune copie ou commande au cours de la migration. Sauvegarder avant upgrade,
retour du schéma par restauration pré-migration, aucun downgrade destructif.

### Contrôles et interface

GET authentifié `/api/v1/maintenance/mode` : état, version, configuration disponible,
statut/date/volume de la dernière copie ; **aucun chemin, nom de fichier ni secret**.
PUT admin avec `{"enabled":true,"version":0,"confirm":true}` pour entrer ; même
structure avec false et version actualisée pour sortir. Acteur actif/admin revérifié,
version obsolète = 409, confirmation absente/refusée = 422, opération déjà en cours =
409. État/audit commités avant mise à jour du cache local. Au démarrage, cache fermé
jusqu'à lecture réussie de la base ; le mode survit à la relance du processus.

Panneau visible dans le dashboard, bannière pour tous les rôles si mode actif ;
commandes réservées admin avec confirmation. Actualisation toutes les 30 s et
manuelle ; un client distant peut donc afficher la bannière avec retard, **les gardes
serveur ne dépendent pas de cette bannière**. Réponse invalide/indisponible = inconnu,
jamais « inactif ». Versions croissantes empêchant une ancienne lecture d'écraser
une réponse de mutation plus récente.

En maintenance : nouveaux cleanup, purge de métriques, optimisation et rotation
planifiées refusés (423), via le garde partagé des opérations lourdes. Réparation
automatique suspendue, avec recontrôle dans le moteur d'actions avant commande.
Les tâches déjà engagées ne sont pas annulées/drainées ; collecte, authentification,
lecture et réglages légers restent actifs. Mono-worker toujours requis. Le cron peut
continuer à enregistrer ses définitions mais pas à lancer les actions lourdes bloquées.

### Copie SQLite préalable explicite

Le bouton admin POST `/maintenance/mode/backup` exige mode actif, confirmation et
version actuelle : `{"version":1,"confirm":true}`. Les pauses de profil et la garde
thermique restent applicables à cette copie (423 si pause/surchauffe). Température
absente n'est pas zéro : aucune garantie thermique sans capteur valide, comme pour
les autres tâches lourdes.

Configuration environnement, sans destination fournie par le navigateur :

- `PHONENAS_MAINTENANCE_BACKUP_DIRECTORY` vide par défaut = copie interdite ;
  dossier privé local dédié précréé 0700, jamais NAS, HOME, dossier du dépôt,
  racine cleanup, logs, ni répertoire publié par un serveur de fichiers.
- `PHONENAS_MAINTENANCE_BACKUP_MAX_BYTES` défaut 128 Mio, plage 1–512 Mio ;
- `PHONENAS_MAINTENANCE_BACKUP_MAX_FILES` défaut 7, plage 1–30.

**Copie SQLite non chiffrée, sensible, fichiers 0600.** Ni fichiers NAS ni variables
secrètes de configuration exportés. Pas de téléchargement HTTP de la copie.
**Cela ne remplace pas FR-F09** : chiffrement et restauration sécurisée complète
restent Phase 4. Aucun répertoire réel configuré ni sauvegarde production ici.

Le moteur de sauvegarde natif stdlib SQLite (`Connection.backup`) produit un
snapshot cohérent incluant les transactions WAL commitées ; une copie brute du
fichier .db aurait été incorrecte. Source readonly issue du bind ORM réellement
utilisé, SQLite fichier normal uniquement (pas mémoire/URI spéciale/autre moteur).
Aucune dépendance ni moteur/service supplémentaire. L'API native et les PRAGMA fixes
page_count/page_size/quick_check constituent une exception technique documentée aux
CRUD ORM : aucun SQL, chemin ou commande libre du client n'est exécuté.

Travail dans un thread récolté avant libération du verrou et du FD parent, même lors
d'annulations répétées ; annulation coopérative et délai cible 30 s. Ce n'est pas un
timeout dur de syscall sur montage bloqué : aucun stockage distant/bind pris en charge.
Parents O_NOFOLLOW, sortie via FD parent, fichier temporaire créé O_EXCL/0600, plafond
de taille, réserve disque de 16 Mio et scan limité à 1000 entrées. Copie par 64 pages,
quick_check, SHA-256 en lecture 64 Kio, fsync fichier/répertoire, publication par lien
sans écraser une copie existante puis retrait du temporaire. Pas de chargement de la
base entière en RAM. Les attaques par un autre processus hostile du même UID restent
hors confinement ; ce mécanisme ne remplace pas une isolation OS.

Aucune purge automatique : plafond atteint = échec, déplacer les archives manuellement
hors application. Une interruption après publication mais avant l'accusé DB peut
laisser une copie non référencée ; l'inspecter manuellement. Les fichiers temporaires
résiduels après crash comptent aussi dans le plafond. L'application ne supprime que
son propre fichier partiel lors d'un échec normal, jamais une ancienne sauvegarde.

### Avant un redémarrage

Intention/audit persistés avant la copie ; état ready seulement après copie vérifiée
et publication. Annulation/crash = unknown, échec = failed ; **le mode maintenance
reste actif**. Une finalisation d'une ancienne version ne peut pas écraser une
nouvelle décision. Au redémarrage de PhoneNAS, un ancien running devient unknown,
sans replay automatique de la copie.

En mode maintenance, le moteur `services.restart` refuse (423) tant qu'il n'existe
pas une copie ready de moins de 900 s, encore présente dans le dossier privé attendu,
régulière/0600, mono-lien, bonne taille et propriétaire. Le checksum enregistré permet
une vérification hors ligne ; ce contrôle de présence n'est pas une signature contre
un adversaire du même UID. Les contrôles et la commande ne sont pas atomiques : une
modification après la dernière vérification ne peut pas être rappelée.

Le snapshot est un **point dans le temps** : la collecte et les comptes peuvent
évoluer ensuite. Aucun restart/reboot n'est lancé par l'entrée en mode ou la copie.
Le redémarrage reste une action manuelle séparée, nommée et auditée, sur service déjà
autorisé, avec budget 3/10 min. Aucun nouvel accès shell/commande de reboot applicatif.
Quitter le mode est une décision admin confirmée qui réautorise les opérations futures,
y compris après un échec de copie ; ce n'est pas un redémarrage.

Retour sécurité : rester en maintenance bloque les nouvelles opérations ; retirer la
configuration de backup interdit les futures copies. Les copies déjà créées ne sont
pas effacées. La sauvegarde ne restaure pas des fichiers supprimés ou la mémoire d'un
service redémarré. Une restauration de DB ancienne peut réintroduire des sessions jadis
révoquées : **restauration production non automatisée**, procédure de révocation des
sessions/rotation de clé et recette de sécurité encore à valider en Phase 4.

### Preuves et état

Tests PC : persistance/rechargement, cache initial fermé, RBAC/confirmation/version,
refus des nouvelles tâches lourdes et réparations, vraie copie de DB temporaire WAL,
checksum/mode 0600, lecture des comptes depuis une restauration isolée distincte du
snapshot, snapshot restauré lui-même en maintenance, garde restart avant/après copie,
copie retirée/périmée, échec/limite de stockage sans purge, symlinks/taille/thermique,
audits indisponibles sans copie, annulations répétées avec thread récolté, finalisation
obsolète ignorée ; UI bannière/rôles/confirmation/échec/réponse incompatible.

FR-C08 FAIT PC pour mode/bannière/blocage/copie SQLite préalable et garde restart des
services nommés ; Android/effets réels REPORTÉS. Pas de sauvegarde chiffrée FR-F09 ni
de restauration production sécurisée déclarées faites. Phase 2 reste EN COURS :
FR-B03 PARTIEL, FR-D05/D08 À FAIRE ; Phase 3 non ouverte.

## Mise à jour — test de notification depuis l'interface FR-D08 (2026-11-30)

Migration additive `0012` : outbox de diagnostic `notification_tests`, distincte des
incidents/règles. Aucun envoi au cours de la migration. Sauvegarder avant upgrade ;
rollback schéma par restauration d'une sauvegarde pré-migration.

### Autorisation explicite

Deux flags serveur sont nécessaires : `PHONENAS_NOTIFICATIONS_ENABLED=true` **et**
`PHONENAS_NOTIFICATION_TESTS_ENABLED=true` (tous deux false par défaut).
L'admin choisit un canal **déjà configuré côté serveur** : Telegram, ntfy, e-mail ou
SMS. Ni destinataire, URL, commande, secret ni texte libre dans le corps API.

GET admin `/api/v1/notification-tests` : flags effectifs, booléens de configuration
et 50 derniers tests. Opérateur/lecteur refusés 403. Aucun token, adresse e-mail,
numéro de téléphone, chemin ou ID propriétaire dans cette vue ; lien acteur/effet
conservé dans l'audit. Le formulaire n'est pas rendu pour opérateur/lecteur.

POST admin avec corps strict `{"channel":"telegram","confirm":true}` : 202
**pending**, pas une réussite d'envoi. Confirmation UI prévenant envoi externe,
SMS éventuellement facturable et horaires de silence ignorés pour ce diagnostic
explicite. Confirmer ne contourne jamais les flags off ; pas de test implicite à
l'ouverture du panneau, à la configuration ni au démarrage de PhoneNAS.

### Limites et traitement

- Une demande par compte et par minute, trois demandes globales par minute,
  compteurs persistants (tous résultats inclus). Réponse 429 + Retry-After 60.
- File limitée à huit intentions pending/sending ; quatre traitées au plus par
  passage, dans le worker de notifications existant après les alertes. Pas de
  nouvelle tâche/service permanent ni dépendance.
- Expiration 120 s après la demande. Propriétaire actif toujours admin, flags et
  configuration revérifiés avant réservation ; flags revérifiés après réservation.
- Aucun accès DB/réseau de ce dispatcher quand flags off. Si les flags sont coupés
  puis réactivés, les anciennes intentions expirées sont skipped, pas envoyées.
  Une intention encore fraîche peut être traitée après réactivation : inspecter
  l'historique avant de réactiver dans les deux minutes suivant une demande.
- Intention et audit commités avant réseau ; pending→sending atomique et durable.
  Message interne fixe « PhoneNAS : test de notification. Aucun incident déclaré. ».
  Aucun épisode d'alerte synthétique créé ou état de règle modifié.
- Adaptateurs de production existants : TLS SMTP, HTTPS Telegram/ntfy sans
  redirections/proxy d'environnement, SMS commande nommée sans shell. Délais des
  adaptateurs et plafond de tentative 6 s ; timeouts et annulations = unknown.
- Sending abandonné depuis plus de 120 s = unknown avec résultat d'audit, jamais
  rejoué automatiquement. Échec/expiration/révocation = résultat générique, aucune
  exception/sortie brute ni URL secrète exposée dans l'API/audit applicatif.

Le résultat `sent` signifie **acceptation par le transport**, pas réception/lecture
par le destinataire (ni preuve de réception du SMS). `unknown` peut correspondre
à une livraison effective : vérifier le canal avant de demander un autre test.
La limite d'une minute ne transforme pas un nouvel essai manuel en exactly-once.
Un SMTP stdlib engagé dans un thread ne peut pas être rappelé par l'annulation du
worker, et la résolution DNS système n'a pas une garantie hard realtime ; la
confirmation distante peut arriver après l'issue locale inconnue.

La demande, l'identité/IP initiales et le résultat sont audités par ID de test.
Mono-worker requis (verrous locaux, pas de quota global multi-processus garanti).
Une révocation après le dernier contrôle ne peut pas rappeler un paquet déjà
parti. La rétention automatique de cette table/audit n'est pas encore ajoutée.
Les diagnostics manuels restent possibles en mode maintenance si l'admin les
confirme et les deux flags sont activés ; l'auto-réparation reste suspendue.

### Interface et retour sécurité

Panneau admin : catalogue sans secrets, confirmation, état pending explicite puis
bouton d'actualisation de l'historique ; aucune affirmation de livraison dès 202.
Flag off/canal absent = bouton désactivé. Couper les flags empêche les envois futurs,
mais ne rappelle pas une tentative déjà engagée. Conserver les flags off tant que
la destination et les permissions/coûts Termux:API ne sont pas validés.

Preuves PC/mock : quatre canaux avec message fixe, pas d'envoi lors de POST,
réservation sending visible avant transport, aucun incident créé, cooldown
persistant après succès, limites globale et file pleine, confirmation/config/RBAC,
compte révoqué, expiration, flag coupé, crash/annulation/timeout sans replay,
échec de commit d'intention sans ligne ni envoi, erreurs/API sans secrets ; UI
confirmation annulable, off, rôle, erreur et distinction file/livraison.
Aucun vrai HTTP/SMTP/SMS de notification envoyé dans cette session.

**FR-D08 FAIT PC/mock**, livraison réelle/permissions Android REPORTÉES.
Phase 2 EN COURS : FR-B03 toujours PARTIEL et FR-D05 À FAIRE. Phase 3 non ouverte.

## Règles actionnables et logs tiers (FR-D05 / FR-B03)

`PHONENAS_AUTOMATIONS_ENABLED=false` par défaut. L'administrateur associe une
seule action fermée à une règle d'alerte dans le dashboard : `service.restart`,
`power.performance`, `power.balanced`, `power.eco` ou `cleanup`. Les notifications
restent celles de la règle source. Les épisodes ouverts avant activation ne sont
pas repris. Délai 60–86400 s entre épisodes ; une intention durable par épisode,
32 actions actives maximum, quatre traitées par tick. Pas de retry implicite ;
`unknown` après interruption exige inspection. Migration additive Alembic 0013,
retour arrière par restauration pré-upgrade uniquement, application arrêtée.

Avant effet : règle/politique/version/propriétaires admin actifs, épisode encore
ouvert, silence, fraîcheur, empreinte cible et maintenance sont revérifiés. Restart
partage le budget existant et exige le flag services ; les profils modifient les
réglages internes, pas les services implicitement. Cleanup ne supprime jamais sans
aperçu et confirmation opérateur/admin liés au jeton utilisateur, avec expiration
et protections du moteur existant. Mode mono-worker obligatoire ; pas de garantie
de transaction atomique entre la DB, un changement concurrent de droits et un effet
externe. Désactiver le flag ou la politique empêche les prochains effets, n'annule
pas ceux engagés. Historique borné en lecture mais rétention physique des actions
et audits non automatisée (surveiller la taille SQLite).

Pour chaque identifiant `PHONENAS_SERVICE_LOG_PATHS`, configurer si nécessaire
`PHONENAS_SERVICE_LOG_FORMATS={"web":"http-common","ssh":"sshd"}`.
Formats fermés : common/combined HTTP (méthode/code/taille seulement), authentification
sshd ISO (résultat fixe sans compte/adresse), statut runit (état/PID/durée). Aucun
URI, en-tête, utilisateur, hôte ou message libre n'est retourné. Inconnu/malformé
est ignoré, jamais affiché brut. `safe-json` reste le défaut. L'interface reçoit par SSE des instantanés du tail borné avec filtres ;
ce n'est pas un transport continu octet par octet.
Pas de rotation/suppression des journaux tiers. Le support exhaustif des formats
arbitraires est volontairement exclu pour éviter la fuite de secrets.

## Ports locaux (FR-B06)

L'opérateur/admin déclenche `GET /api/v1/services/ports` depuis « Ports locaux ».
Aucune commande, sonde distante, résolution DNS, écoute supplémentaire ou modification
réseau : lecture de `/proc/net/{tcp,tcp6,udp,udp6}` et des descripteurs des PID
supervisés du dernier échantillon frais. TCP LISTEN et UDP non connectés uniquement ;
UDP n'a pas de notion de LISTEN et ne prouve pas qu'un service répond. IPv4/IPv6
séparés. Adresses masquées, aucun chemin FD/nom de processus/inode renvoyé.

Attribution par inode socket uniquement au PID direct, pas par port conventionnel,
ni aux processus enfants. Le starttime du PID est revérifié pendant la lecture ;
une réutilisation antérieure du PID depuis l'échantillon ou une fermeture/réouverture
de socket reste une course possible : diagnostic instantané best effort, jamais une
preuve d'identité pour autoriser une action. Échantillon périmé : aucune attribution.
Service absent du résultat ≠ service arrêté ; socket non attribuée ≠ socket orpheline.

Cache RAM 10 s sous verrou, invalide si PID/fraîcheur changent, aucun stockage SQLite.
Limites : huit PID, 256 FD/PID, 256 Kio/table, 512 entrées, budget coopératif 1 s.
I/O hors boucle asyncio ; le budget ne peut pas interrompre un appel noyau bloqué.
Lectures refusées (notamment SELinux Android), fichiers absents, données malformées
ou limites atteintes donnent `partial`/`unavailable`, jamais un faux résultat complet.
L'accès reste authentifié opérateur/admin ; aucune permission root demandée. Il ne
s'agit ni d'un inventaire exhaustif inter-UID ni d'une preuve d'accessibilité LAN.
Rollback : retirer le panneau/route ; aucune migration ni modification système.

## Sondes personnalisées (FR-B07)

`PHONENAS_HEALTH_CHECKS_ENABLED=false` et `PHONENAS_HEALTH_CHECKS=[]` par défaut.
Les définitions sont un tableau JSON dans l'environnement privé serveur, pas des
instructions shell transmises par le navigateur. Exemple désactivé sans effet :

```dotenv
PHONENAS_HEALTH_CHECKS_ENABLED=false
PHONENAS_HEALTH_CHECKS=[{"name":"web-local","kind":"http","host":"127.0.0.1","port":8080,"path":"/health","expected_status":200},{"name":"ssh-port","kind":"tcp","host":"127.0.0.1","port":8022},{"name":"worker-state","kind":"service.status","service":"nouveau-worker"}]
```

Après revue/autorisation de la cible et de sa fréquence, un opérateur système peut
activer le flag et redémarrer dans un créneau approuvé. **Cela déclenche du trafic**
à chaque cycle de collecte : ne pas activer sur production/réseau/hotspot sans
accord explicite. Aucune sonde réelle n'a été activée pour cette livraison.

Huit sondes uniques maximum, noms fermés (32 caractères), concurrence deux,
deadline une seconde/sonde et cinq secondes/provider. HTTP GET sans authentification,
sans lecture du corps, sans redirection/proxy d'environnement ; uniquement chemins
sans query/fragment/identifiants et IP littérales RFC1918/loopback/ULA. Pas de DNS,
URL libre, métadonnées link-local, IP publique, TLS ou secret de service. Pour un
service TLS, préférer une sonde TCP (prouve la connexion, pas la santé applicative).
La commande autorisée est exclusivement `sv status NOM` avec NOM supervisé, pas une
commande personnalisée arbitraire. Ces restrictions sont l'application du catalogue
d'actions nommées, non l'abandon des vérifications « commande » du cahier.

`custom_health.<nom>` : 1 réponse attendue, 0 réponse négative/connexion TCP refusée,
None inconnu/timeout/permissions ; mêmes historique, export et règles d'alerte que les
autres mesures. Par exemple règle `custom_health.web-local eq 0` avec durée/cooldown
et canaux existants. La lecture UI/API ne déclenche aucune sonde et masque les
cibles ; valeurs périmées/flag off deviennent inconnues. Pas de retry dans un cycle.
Les probes sont des lectures légères ; la maintenance ne les annule pas. Rollback :
flag off + redémarrage approuvé, aucun nouveau schéma/service/dependency.

## Processus et recommandations (FR-C06 / FR-C09 / FR-C10)

Le panneau Diagnostics expose des conseils seulement, jamais de kill, baisse de
charge imposée ou changement réseau/profil implicite.

- Processus : opérateur/admin, deux lectures /proc séparées d'au moins 100 ms,
  même UID uniquement, 512 processus/4096 entrées maximum, 4096 octets/stat,
  deadline coopérative 300 ms/scan, cache 10 s et top 20. CPU relatif à un cœur
  (peut dépasser 100 %), RSS indicative/non exclusive, PID réutilisé → CPU inconnu.
  Aucun nom de processus/argument/environnement renvoyé. Conseil si CPU ≥50 % d'un
  cœur ou RSS ≥100 Mio : inspecter le PID/envisager Éco, sans exécuter de mutation.
  Mesure courte, pas une moyenne longue ; /proc masqué par Android reste partiel.
- Disque : régression linéaire des moyennes horaires `free_bytes` sur sept jours,
  neuf sources maximum (racine + huit chemins configurés), requête ≤2000 lignes.
  Au moins 24 points couvrant 24 h, dernier point ≤2 h, aucun trou >3 h. Pas de
  prévision si tendance stable/libératrice, R²<0,7 ou horizon >3650 jours. Renvoie
  une raison et une valeur nulle, jamais « zéro jour » faute de données. Moyennes
  et extrapolation ne garantissent pas une date réelle ; changements d'usage,
  montage remplacé ou nettoyage peuvent invalider la tendance. Source affichée
  par identifiant interne, pas son chemin privé.
- Conseils : température ≥60 °C et disque ≥90 % sur échantillon frais ≤180 s ;
  batterie pleine : minimum horaire ≥99,5 % sur **72 heures complètes consécutives**,
  au moins 60 mesures/heure, et batterie actuelle encore pleine/fraîche. Des trous
  ou une moyenne seule ne suffisent pas. Il s'agit d'observations échantillonnées,
  pas de preuve physique continue ni d'autorisation d'appliquer une limite de charge.
  Ne pas écrire dans sysfs ni installer de mécanisme de charge pour ce conseil.

Aucun fichier du processus cible n'est modifié, aucun historique supplémentaire
n'est écrit. Pas de nouveau moteur DB/dépendance ; prévisions/conseils dérivés des
agrégats existants. Limites RAM/CPU sur téléphone restent à mesurer ; ces bornes ne
constituent pas une attestation des KPI.
