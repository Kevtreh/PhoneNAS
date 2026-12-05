# Phase 3 — WebDAV, faisabilité Termux et sauvegardes locales

Référence : cahier FR-E07–E10, `SUIVI_PROJET.md`, Linear PHO-5.
Aucun service permanent ajouté ; aucune ouverture réseau ni installation de paquet
sur un téléphone par le code de ce lot. Tous les flags sont off par défaut.

## WebDAV intégré FR-E07

Activer explicitement `PHONENAS_NAS_ENABLED` et
`PHONENAS_NAS_WEBDAV_ENABLED` sur l'instance locale. URL :
`/api/v1/dav/ALIAS/` avec authentification **Bearer** existante, sessions révocables.
Le client doit permettre l'en-tête Authorization configurable, par exemple un
client de type rclone WebDAV ; ne pas mettre de jeton dans l'URL/ligne de commande/
historique shell. Utiliser son fichier de configuration privé ou un gestionnaire
de secrets. Le jeton d'accès reste court : renouvellement via l'auth locale et
mise à jour du client, pas de jeton permanent ajouté pour contourner la révocation.

Fonctions : OPTIONS, PROPFIND Depth 0/1 (corps vide, allprop ou sélection prop),
GET/HEAD avec Range du backend NAS, espaces privés par compte. XML UTF-8 ≤4 Kio,
DTD/entités/commentaires refusés, 32 propriétés max, propriétés non supportées en
propstat 404. Collection ≤1000 entrées. href encodé/échappé par bibliothèques
standard. Le serveur ne se prétend pas implémentation DAV complète classe 1.
Montage **lecture seule** : PUT/MOVE/DELETE/MKCOL/LOCK/PROPPATCH/COPY refusés ; les
mutations restent dans l'explorateur audité/reprenable et sa corbeille. Pas de Basic
avec mot de passe NAS transmis au client de montage, pas de contournement RBAC.

Écart fonctionnel explicite : pas de montage Windows natif Basic, pas de propriétés
arbitraires/ETag/date de modification/locks, pas de montage en écriture. Les tests
HTTP PROPFIND/lecture ne constituent pas une preuve d'un montage OS réel. La recette
client PC/téléphone reste À FAIRE, **pas** classée uniquement validation matérielle.
Le client doit envoyer Depth 0/1 ; infinity est refusé. Pas de proxy cloud vers DAV.

## FR-E08 — SFTP/SMB, étude de faisabilité et diagnostic

Sources lues via GitHub (métadonnées, jamais exécutées), révision de l'arbre Termux
observée `943bbd68f054b0fbd60c2414f3e7830dda268af7` :
- `termux/termux-packages/packages/openssh/build.sh` : dépend explicitement de
  openssh-sftp-server ; recette paquet disponible, pas preuve de fonctionnement Pixel.
- `packages/samba/build.sh` : recette Samba et nombreuses dépendances présentes.
- `packages/rsync/build.sh` : recette rsync présente, avec dépendances SSH/compression.

Liens source :
https://github.com/termux/termux-packages/tree/943bbd68f054b0fbd60c2414f3e7830dda268af7/packages

`GET /api/v1/nas/protocols` (opérateur/admin) découvre uniquement la présence des
exécutables sshd/sftp-server/smbd/rsync, retourne des booléens sans chemins privés,
sans démarrer/installer quoi que ce soit. Présent != compatible, isolé ou actif.

Décision de sécurité : **pas d'activation automatique** d'un serveur SSH/Samba sous
l'UID Termux partagé. Un compte Linux Termux n'est pas un compte RBAC PhoneNAS et
un sshd standard ne garantit pas le cloisonnement `user-ID`/quotas/corbeille du NAS.
Un chroot OpenSSH n'est pas réputé disponible sans privilèges ni évalué sur Pixel.
ForceCommand internal-sftp sans chroot ne constitue pas ce confinement. SMB ajoute
une surface réseau/poids sans isolation validée. Port non privilégié ou clés SSH
ne résolvent pas seuls cette séparation. Aucun mot de passe NAS réutilisé.

FR-E08 : étude/diagnostic réalisés, **service de partage BLOQUÉ** sur isolation
hôte et autorisation explicite de nouveau service/réseau. Pas abandonné, pas fait
sur la seule existence d'une recette paquet. Pour débloquer : démontrer isolation
réelle hors UID commun/stockage système, tests accès croisés et quotas, puis
approbation des paquets/services/interfaces/ports avant mise en œuvre matérielle.
WebDAV et explorateur restent les accès cloisonnés sans nouveau daemon.

## FR-E09/E10 — profils rsync, snapshots et rapports

Dépendance **optionnelle externe** : rsync (pas de daemon rsyncd, pas de paquet
Python supplémentaire). Aucun paquet automatiquement installé ; si absent, un
run reste un échec documenté, jamais une sauvegarde factice réussie. Sur Termux,
installation à approuver puis paquet officiel signé, pas compilation d'une recette
build.sh sur le téléphone. Version et compatibilité réelles à vérifier avant usage.

Configurer un répertoire de destination absolu existant **0700**, hors racines
NAS/home/dépôt et sans symlink dans ses composants ; ne pas stocker dans Git.
Exemple de structure JSON pour `PHONENAS_NAS_BACKUP_PROFILES` (adapter aux racines
locales réelles ; ce n'est pas une commande d'activation) :

```json
[{"name":"documents","owner_id":1,"root":"private","path":"Documents","cron":"0 3 * * *","enabled":false,"max_bytes":67108864}]
```

Double opt-in NAS + `PHONENAS_NAS_BACKUPS_ENABLED=false`, huit profils max,
32 snapshots/répertoire par défaut (1–128 configurable). Budget 64 Mio/profil max,
1000 entrées/profondeur16, inventaires SHA-256 chacun bornés à10s. Chemins/fichiers
cachés refusés comme le NAS ; choisir un **sous-dossier de données**, pas la racine
qui contient les répertoires internes uploads/corbeille. Sources locales dans
l'espace NAS privé (dossiers du téléphone gérés par PhoneNAS). Sources distantes
SSH/URL non implémentées ; aucune destination/shell/option réseau acceptée par API.
Extension hors racine NAS nécessite étude d'autorisation, pas un chemin absolu libre.

API (propriétaire opérateur/admin pour exécution, lecteur peut lire ses rapports) :
- GET `/api/v1/nas/backups` : profils propres à l'utilisateur, sans chemin destination.
- GET `/api/v1/nas/backups/runs` : 100 derniers rapports propres, sans sortie rsync.
- POST `/{profil}/run` : `{ "operation":"backup", "confirm":true }`.
- Vérifier : operation verify + snapshot ID valide du même profil/propriétaire.
- Restaurer : operation restore + snapshot ID + destination relative **inexistante**
  + confirm true ; le répertoire parent doit exister. Pas de suppression/écrasement.

Panneau « Sauvegardes et intégrité » : lecture des profils/rapports, confirmation
avant backup/verify/restore, rôles d'affichage, résultat inconnu signalé sans retry.
Profil configuré enabled=false désactive le cron mais permet une action manuelle
confirmée si le flag global est actif. Le propriétaire doit rester actif opérateur/
admin au début d'exécution ; aucune exécution inter-compte même par un autre admin.

La boucle de maintenance existante évalue cron UTC toutes les15s ; pas de thread ni
service permanent nouveau. Occurrence réservée durablement avant effet, clé unique
profil/minute ; pas de catch-up après arrêt, pas de replay/retry d'une occurrence
échouée. État running retrouvé au démarrage → interrupted sans adoption ni effacement.
Un verrou partagé NAS empêche les mutations concurrentes par l'application pendant
l'opération ; mode **mono-worker**. Suspension maintenance/énergie/thermique vérifiée
au démarrage seulement ; un run commencé n'est pas interrompu par un nouveau profil.

Copie rsync sans shell via arguments constants et dir_fds hérités : recursive,
times, checksum, no-links/safe-links, no-devices/no-specials/max-size. Pas de delete,
remote, daemon, compression, option utilisateur ou sortie brute dans logs/API.
Timeout60s ; enfant tué et attendu avant fermeture des FDs même sur annulation.
L'empreinte de source avant/après et de destination doivent concorder avant état ok.
Manifestes SHA-256 privés, fichiers/dossiers fsync puis rapport ok. Ce n'est pas une
capture atomique face à un autre processus même UID ; la frontière même UID n'est
pas corrigée par rsync ni par le hash. Manifeste non signé : corruption détectable,
pas authentification contre attaquant capable de modifier snapshot ET manifeste.

Vérification relit les octets et compare le manifeste. Restauration vérifie d'abord
le snapshot, réserve le quota (usage inclut corbeille/temporaires), crée un nouveau
dossier exclusif puis recopie/compare/fsync. Ne jamais supprimer une source sur la
seule présence d'un rapport backup ok : ouvrir et vérifier le dossier restauré.
Échec/timeout/annulation : snapshot/dossier partiel **conservé**, compté dans la
capacité/quota, jamais réadopté comme valide. Un crash entre fsync et commit reste
interrupted/inconnu. Les nettoyages sont manuels après inspection/confirmation,
aucune purge/prune destructive automatique. Rapports DB conservés, lecture bornée
mais rétention physique non automatisée ; surveiller croissance et espace libre.

Les snapshots sont **non chiffrés**, destinés à un stockage privé local ; FR-F09
reste Phase4. Aucun Supabase/Internet/Vercel utilisé pour données NAS. Un snapshot
sur le même disque n'est pas une sauvegarde hors sinistre ; USB/second disque et
restauration matérielle à valider. Le budget CPU/RAM Android n'est pas mesuré.
Les inventaires/fsync sont synchrones bornés, peuvent bloquer la boucle : objectif
latence sous charge non validé et optimisation restant à traiter avant validation
performance. Les plafonds fonctionnels ne valent pas un benchmark de performance.

## Preuves et limites de recette

Tests backend : protocole DAV, refus chemins/liens/DTD/projections non bornées,
isolement, copies/manifeste/corruption/quota/capacité/annulation/récupération,
occurrence cron unique, RBAC et confirmations. Fournisseur rsync **simulé dans un
processus distinct** pour suite reproductible sans paquet Termux : pas preuve du
binaire rsync réel. Une tentative de compilation rsync3.4.1 dans /tmp uniquement a
échoué faute d'aclocal ; aucun paquet installé ni artefact versionné. Elle n'est
pas une preuve de compatibilité et n'est pas utilisée en production.

J4 PC/mock : test enchaîne upload durable → partage invité → sauvegarde → suppression
vers corbeille → restauration exclusive → téléchargement identique. J4 réel,
montage client DAV et fournisseur rsync réel restent non validés. La phase3 ne doit
pas être clôturée sur les seuls mocks si ces fonctions/écarts restent ouverts.

Un test d'intégration supplémentaire `test_real_rsync_backup_verify_restore`
utilise le vrai rsync lorsqu'il est présent ; il est explicitement **skipped** si
absent, jamais remplacé par le mock. La CI exige désormais `command -v rsync` sur
son runner PC avant pytest. Le résultat distant doit être lu avant de transformer
cette préparation en preuve d'intégration réussie. Téléchargement de l'archive de
release GitHub tenté ensuite : redirection release-assets inaccessible dans le
sandbox, pas de contournement ni d'installation/compilation réussie prétendue.

### Résultat CI du lot ff6221b

Run GitHub Actions **47305500997 : success**. API jobs : étape exigeant le vrai
exécutable rsync success, puis pytest+coverage success, frontend success. Cela ajoute
une preuve d'intégration fournisseur sur runner PC, distincte du skip local et de
la compatibilité Termux non validée. Les logs bruts n'ont pas pu être téléchargés
(redirection hors hôtes accessibles) ; aucun nombre exact de tests distant inventé.

### Complément recette cliente (session suivante)

`tests/test_dav_client.py` utilise réellement webdav4 0.11.0 et son filesystem
fsspec pour ls/open/read/seek, noms UTF-8/espaces/& ; refus mkdir et révocation
propriétaire vérifiés. Seul le transport HTTP sync→ASGI est adapté pour ne pas
ouvrir de socket : protocole, parsing client, filesystem et backend ne sont pas
mockés. Dépendances ajoutées à l'extra **dev**, aucune dépendance runtime Termux.
C'est une preuve de montage **virtuel applicatif PC**, pas FUSE/kernel ni Windows
natif. Compatibilité corrigée : PROPFIND sans Depth →0 (déviation bornée explicite
au défaut RFC infinity), infinity explicite toujours refusé. Cette preuve remplace
le manque de recette cliente applicative historique, sans changer le mode lecture
seule ni promettre tous les clients OS. Aucun service permanent ou port ouvert.
