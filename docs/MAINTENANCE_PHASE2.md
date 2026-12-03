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
