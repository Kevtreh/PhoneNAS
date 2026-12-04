# NAS Phase 3 — socle en construction

État : **Phase 3 EN COURS**, pas une recette complète v0.3. Les fonctions absentes
ne sont pas classées en tests matériels. Les paramètres NAS sont **off par défaut**.

## Configuration privée (aucune exécution sur production dans cette session)

Précréer un répertoire dédié privé 0700 appartenant à l'UID de l'API, sur un stockage
local normal. Ne pas désigner HOME, dépôt, racine système, base, dossiers cleanup,
logs ou copies de maintenance. Exemple indicatif, pas une commande à appliquer :

```dotenv
PHONENAS_NAS_ENABLED=false
PHONENAS_NAS_ROOTS={"documents":"/srv/phonenas-documents"}
PHONENAS_NAS_DEFAULT_QUOTA_BYTES=1073741824
PHONENAS_NAS_USER_QUOTAS={"1":2147483648}
PHONENAS_NAS_UPLOAD_MAX_BYTES=67108864
PHONENAS_NAS_TRASH_RETENTION_DAYS=30
```

Activer le NAS implique une **purge automatique irréversible** après rétention des
objets de corbeille. L'activation sur une instance réelle doit être précédée d'une
revue des racines, droits, sauvegardes et de l'accord opérationnel. Ne jamais
utiliser un dossier contenant des données existantes comme bac d'essai.

Chaque racine contient des espaces `user-ID` 0700. Les lecteurs ne voient que leur
espace et peuvent télécharger ; opérateurs/admins peuvent modifier uniquement
leur propre espace. Un admin ne dispose pas de contournement d'identité pour lire
les fichiers d'un autre utilisateur. Pas de partage implicite entre comptes.
Les noms/chemins relatifs sont affichés au propriétaire, pas les chemins serveur.

## API et interface actuellement réalisées

Panneau « Fichiers NAS privés », ouverture explicite (aucune requête au montage).
Routes sous `/api/v1/nas`, authentification Bearer requise :

- `GET /roots`, `/entries?root=ALIAS&path=RELATIF` ; navigation, 1000 entrées/dossier.
- `POST /folders` : `{root,path}` ; création, jamais un chemin absolu.
- `POST /move` : `{root,path,destination}` ; renomme/déplace fichier ou dossier dans
  la même racine, **sans remplacement**, via `renameat2(RENAME_NOREPLACE)` libc.
  Linux/Termux sans cette primitive : refus fermé, pas de fallback écrasant.
- `POST /uploads` : `{root,path,size}` ; huit transferts simultanés maximum, un par
  compte, taille déclarée et quota avant réservation ; `GET /uploads/ID` retourne
  l'offset accepté ; `PATCH /uploads/ID?offset=N` corps binaire ≤1 Mio ; deux blocs
  reçus simultanément maximum, deadline réception 10 s ; `POST /uploads/ID/complete`
  publie atomiquement sans remplacement ; `DELETE /uploads/ID` annule le temporaire.
  ID lié au compte, pas un droit de lecture public. UI multi-fichiers séquentielle,
  reprise après reconnexion/redémarrage via réservation durable et sélection du fichier,
  interrogation offset et vérification du préfixe SHA-256 avant reprise.
- `GET /download` : streaming par blocs 64 Kio, fichier ouvert sans suivre de lien,
  Range simple `bytes=debut-fin`, `bytes=debut-` ou `bytes=-suffixe`,
  206/416 et Content-Range ; HEAD sans corps. Pas de multipart Range. Téléchargement navigateur par blob limité
  à 64 Mio dans le panneau (API par flux n'utilise pas un blob serveur).
- `GET /preview` : ≤8 Mio, texte UTF-8 ≤256 Kio, PNG/JPEG/PDF/Ogg/MP4 reconnus par
  signature. Jamais HTML/SVG actif ; texte rendu via React dans pre, PDF iframe
  sandbox, nosniff/CSP sandbox/no-store ; en-tête attachment côté API. MIME par
  signature ne certifie pas l'innocuité d'un décodeur média. Aperçus binaires hors
  liste refusés 415, limites 413 ; lecture média par blob dans ce premier panneau.
- `POST /trash` : `{root,path}` renomme fichier/dossier dans la corbeille cachée ;
  `GET /trash` et `POST /trash/ID/restore` ; métadonnées ORM/Alembic 0014, propriétaire
  lié et restauration sans écrasement. La corbeille compte dans le quota. Scheduler
  existant purge au plus 16 objets éligibles/tick ; maintenance suspend la purge.
  Intentions durablement pending/restoring/purging non rejouées automatiquement
  après crash : inspection requise, pas de garantie d'atomicité DB/fichiers.
- `GET /duplicates?root=ALIAS` : SHA-256 lecture seule dans l'espace privé, 1000
  fichiers/entrées, 64 Mio lus, 3 s coopératives et profondeur 16 ; fichier modifié
  pendant hash → refus, aucun conseil de suppression automatique. Quota/doublons
  ignorent les chemins cachés en affichage, usage quota inclut cachés/temporaires.
- `GET /storage?root=ALIAS` : espace total/disponible via fstatvfs ; détection USB
  seulement si sysfs permet d'identifier le périphérique USB. Sinon **inconnu**, pas
  « pas USB ». Point de montage présenté par alias configuré, aucun montage,
  démontage, formatage, scan distant ou installation Termux.

## Confinement et bornes

Chemins relatifs UTF-8 ≤1024 octets, profondeur ≤16, composant ≤128 octets ; refus
des composants vides/dot/dotdot/cachés, contrôles Unicode et caractères ambigus
(backslash, deux-points, pourcent). Aucun décodage URL supplémentaire. Ouverture de
chaque composant par `dir_fd`, `O_DIRECTORY|O_NOFOLLOW|O_CLOEXEC` depuis `/`, fichiers
`O_NOFOLLOW|O_NONBLOCK`, regular/nlink=1 et même périphérique ; pas de FIFO/device.
Les noms internes corbeille/transfert sont générés aléatoirement, jamais fournis
par l'API. Montage traversant détecté par st_dev ; **bind mount même périphérique
et attaquant du même UID hors modèle de confinement noyau**. Aucune garantie face
à une mutation arbitraire des fichiers par un processus de même UID.

Quota utilisateur cumulé sur toutes les racines configurées, y compris corbeille
et temporaires : inventaire borné 10000 entrées/racine/profondeur 16 ; dépassement
ou type douteux refuse l'upload. Un transfert actif/compte et verrou mono-instance
empêchent les réservations concurrentes applicatives. Pas de quota noyau ni de
protection contre les écritures externes du même UID. Inventaires et quelques
opérations FS synchrones bornées peuvent bloquer la boucle sur stockage lent :
optimisation/revue d'annulation avant validation finale. Répertoire monté distant
non pris en charge par cette preuve PC.

Uploads durables depuis **0015** : réservations/offset/taille/identité inode-device et
empreinte racine/espace stockés en SQLite, aucun FD conservé entre requêtes.
L'offset n'est commité qu'après `pwrite` + `fsync`. Si le processus s'arrête entre
fsync et commit, une queue non acquittée peut exister : le client relit l'offset
commité et réécrit depuis cet offset, pas depuis la taille du temporaire. Aucun
préfixe non acquitté n'est annoncé reçu. Les quotas sont revérifiés avant blocs et
finalisation, y compris après réduction d'un quota configuré.

Réservation **24 heures** (depuis création, pas rafraîchie par les blocs) ; expiration
bloque la reprise mais pas l'annulation explicite. Les réservations expirées restent
visibles et comptent dans l'admission (huit globalement, une par compte) jusqu'à
annulation/réconciliation ; aucun fichier inconnu n'est supprimé automatiquement.
Le manque d'annulation d'un compte désactivé peut ainsi bloquer un slot ; procédure
administrative d'inspection/rétention des métadonnées à compléter avant recette finale.
Les autres utilisateurs ne voient ni ne libèrent cette réservation.

`GET /uploads` retrouve les transferts du compte après reconnexion. Pour reprendre
avec le panneau, sélectionner un fichier de même taille ; son préfixe déjà reçu est
vérifié par SHA-256 (`POST /uploads/ID/verify`, champs offset/sha256). Un préfixe
différent n'est pas mélangé au transfert. Ce contrôle ne certifie pas que le suffixe
local non encore reçu est identique au fichier d'origine : l'utilisateur doit choisir
le bon fichier. WebCrypto exige HTTPS (ou origine navigateur de confiance comme
localhost) ; sans contexte sécurisé, la reprise UI est refusée plutôt que non vérifiée.
API utilisable avec client de transfert approprié ; aucun bearer/local File stocké en
localStorage. Interface limitée à **64 Mio/fichier** pour borner les buffers de hash
et téléchargements ; l'API reste bornée par NAS_UPLOAD_MAX_BYTES (≤1 Gio).

Publication : intention `publishing` commitée avant `renameat2(NOREPLACE)` atomique,
fsync des dossiers puis état completed. Annulation : intention cancelling avant
unlink du temporaire identifié. Après interruption, `POST /uploads/ID/reconcile`
avec `{confirm:true}` inspecte les identités et ajuste uniquement l'état DB, **sans
répéter rename/unlink**. Destination remplacée, racine/espace changé ou lien suspect
→ refus fermé. Une création interrompue sans inode stocké peut être explicitement
adoptée uniquement si le temporaire est un fichier vide privé du bon UID sur le
même périphérique ; absent → réservation annulée, contenu non vide/inconnu → inspection
manuelle. Ne pas appeler « rollback » une issue incertaine après effet externe.

Les anciens `.upload-*` créés avant 0015 ne sont pas adoptés ou purgés : achever ou
annuler les anciens transferts **avant** l'arrêt/migration. À défaut, conserver et
inspecter les temporaires privés, comptés dans le quota ; anciennes sessions RAM
perdues non récupérables automatiquement. Aucun traitement destructif de l'ancien
stockage n'est réalisé par la migration additive.

Mutations auditées avant effet, cibles d'audit par alias sans chemin/nom de fichier.
Échec audit avant effet → pas de mutation ; échec audit après effet → état à vérifier,
pas un rollback. Mono-worker obligatoire. Maintenance/profil pause/thermique
suspendent création/blocs/finalisation des uploads ; pas d'annulation d'un bloc déjà
engagé. Le streaming ne réévalue pas l'autorisation entre chaque bloc déjà autorisé.

## Reste ouvert avant sortie de Phase 3

- Revue finale reprise/expiration/rétention de réservations de comptes désactivés,
  anciens temporaires pré-0015 et validation médias ; revue bornes/I/O/annulation.
- FR-E06 liens temporaires (expiration/mot de passe/limite téléchargements).
- FR-E07 WebDAV intégré avec authentification et sécurité identiques au NAS.
- FR-E08 SFTP/SMB selon faisabilité, sans installer/exposer un daemon de production.
- FR-E09/E10 sauvegardes rsync/restic planifiées et rapport/intégrité/restauration.
- FR-E12 point de montage détaillé/compatibilité réelle USB ; détection actuelle
  limitée aux racines déjà configurées/montées, non gestion complète.
- Recette globale J4 fichier envoyé/partagé/sauvegardé/restauré, tests sécurité
  supplémentaires et documentation finale. Aucun de ces éléments n'est déclaré FAIT.

Migrations 0014/0015 additives seulement, retour arrière par restauration cohérente
pré-migration API arrêtée ; données NAS à sauvegarder séparément, jamais dans Git.
Essais Android/runit/USB/montages et KPI toujours REPORTÉS, pas réussis implicitement.
