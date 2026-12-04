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

## Liens temporaires FR-E06 — lot 0016

Double opt-in `NAS_ENABLED` + `NAS_SHARES_ENABLED=false` par défaut. La création
via panneau « Partages temporaires NAS » exige rôle opérateur/admin, fichier privé
régulier sans lien, confirmation humaine, taille ≤64 Mio, expiration 60 s–7 jours
et 1–100 demandes acceptées. Huit liens actifs/compte et 32 globalement. Catalogue
lié au propriétaire ; lecteur refusé, pas de droit de lire les fichiers d'autrui.

Le jeton aléatoire 256 bits n'est montré qu'une fois dans le lien `/shared#JETON` ;
SQLite stocke uniquement SHA-256 du jeton (pas de jeton dans chemin HTTP/query).
Le destinataire ouvre la page locale /shared, dont le JS efface le fragment de
l'historique courant et ne transmet le secret que dans le corps du POST explicite
`/api/v1/nas/shares/download`, sans cookies/referrer. Ne pas activer de journalisation
des corps, analytics, extensions ou capture d'écran contenant le lien. Le fragment
peut être vu par le navigateur/extensions avant effacement : ce n'est pas une
protection contre un poste client compromis. Lien perdu : révoquer et en recréer un,
pas de récupération du secret depuis le catalogue. Mot de passe facultatif ≥12
caractères, hash Argon2id ; le communiquer par un canal séparé. HTTPS ou VPN de
confiance requis en déploiement ; ne pas transmettre de secret sur réseau non fiable.

Avant chaque demande : NAS/partage opt-ins, propriétaire actif encore opérateur/admin,
expiration, révocation, limite, empreinte du fichier/dossier/racine sont revérifiés.
Modifier/déplacer/remplacer le fichier ou son dossier invalide le lien. L'empreinte
lie inode/device/taille/mtime/ctime ; pas une garantie contre l'attaquant même UID.
Ouverture O_NOFOLLOW et fichier régulier nlink=1, pas de parcours libre côté invité.
Nom de téléchargement fixe shared-file.bin pour ne pas divulguer de nom privé.

Compteur et intention d'audit commis **avant le premier octet** ; une tentative
acceptée interrompue ou sans livraison complète consomme une unité. Pas d'exactly-once
réseau ni d'attestation de téléchargement achevé. La révocation ne coupe pas un flux
déjà autorisé. Pas de Range/reprise invité à ce stade (chaque nouvelle demande valide
consomme une unité). Mode mono-worker ; quatre flux invités maximum, admission
5 essais/IP/minute et 32 globalement/minute, mémoire 128 IP maximum, deux slots
Argon2 partagés. Limites d'admission en RAM remises à zéro au redémarrage ; quota
de téléchargements en DB durable. Les IP proxy ne sont pas prises depuis un header
arbitraire ; proxy de confiance à configurer correctement pour ne pas fusionner tous
les clients. Aucun retry automatique après issue inconnue. Les plafonds mémoire/flux
ne sont pas un test de résistance DoS ou un audit complet de l'exposition distante.

`DELETE /shares/ID` révoque uniquement les liens de son compte, même flags off.
Métadonnées historiques conservées (lecture 100 derniers), rétention physique non
automatisée. Migration Alembic 0016 additive ; aucune donnée ni copie dans un cloud.
Déploiement cloud : voir `CLOUD_OPTIONNEL.md` ; prévisualisation Vercel isolée du
partage et NAS, Supabase non connecté au runtime. WebDAV/SFTP/sauvegardes et recette
J4 restent ouverts, pas de clôture de Phase 3 par l'ajout du partage seulement.

### Suite FR-E07–E10

Implémentation DAV lecture seule, profils rsync/snapshots/restauration, rapports et
SHA-256 : voir `NAS_PROTOCOLS_BACKUPS.md`. API, politique de copie sans écrasement,
cron UTC, limites, preuves mock et écarts de compatibilité y sont explicités.
Aucune clôture globale implicite : le service SFTP/SMB reste BLOQUÉ sur isolation et
accord réseau ; montage client DAV et rsync réel doivent être prouvés séparément.

### Corbeille : identité durable et inspection après interruption (0018)

Les nouvelles entrées enregistrent avant rename l'identité de l'espace et de l'objet
(racine configurée, dev/inode espace, dev/inode/type objet). fsync des dossiers après
rename. Restauration et purge vérifient cette identité : changement de racine,
fichier remplacé, lien ou ancien enregistrement sans empreinte → refus fermé. Les
anciennes entrées 0014–0017 ont empreinte vide et **ne sont plus purgées/restaurées
automatiquement** : conserver les données, inspection manuelle avant toute action.
Aucune adoption automatique n'est proposée pour ces objets non identifiables.

`POST /nas/trash/ID/reconcile {"confirm":true}` et bouton Inspecter (opérateur
propriétaire) inspectent pending/restoring : objet attendu dans corbeille seulement
→trashed ; dans emplacement d'origine seulement →cancelled/restored. Pas de replay
de déplacement/suppression. Identité ambiguë/absente →409 ; purging/unknown ne sont
jamais réarmés en purge automatique (unknown/missing restent visibles). Une purge
interrompue n'est jamais présentée comme complètement réussie. Tests de pannes de
commit après rename et absence de replay, purge/remplacement/racine/legacy ajoutés.
L'identité inode n'est pas un hash de contenu et ne corrige ni attaquant même UID
ni réutilisation volontaire d'inode ; conserver les permissions privées. Les états
inconnus requièrent inspection, pas de bouton de suppression aveugle.

### Lecture directe audio/vidéo Range (complément FR-E03)

Pour `.ogg`, `.wav`, `.mp4`, l'UI obtient explicitement via bearer un grant média
60s maximum (jamais plus long que le bearer courant), puis `<audio>/<video>` lit
par requêtes HTTP GET/HEAD/Range sans charger le fichier complet en Blob. Pas de
transcodage ; signature Ogg/WAV/MP4 vérifiée côté serveur, pas de confiance dans
l'extension. Les autres aperçus image/PDF/texte conservent les bornes historiques.
Un codec absent du navigateur n'est pas rendu compatible par une signature MIME ;
validation de décodage réelle navigateur/téléphone et codec à distinguer des tests
protocolaires. Fermer/rouvrir l'aperçu à expiration ; pas de renouvellement caché.

Le grant JWT a audience/type distincts des tokens API et n'est **jamais** dans
l'URL/réponse JSON : cookie HttpOnly, SameSite Strict, Secure en production, Path
limité à /api/v1/nas/media/stream, cache no-store. L'URL contient seulement un
identifiant public non autorisant ; sans cookie associé elle donne401. Grant lié
session révocable/propriétaire actif/root/path/empreinte inode/mtime/ctime/taille.
Le cookie média n'authentifie aucune autre API. Pas de corps/cookie/headers sensibles
dans les logs. Connexion HTTPS de confiance requise en production ; SameSite n'est
pas une garantie contre XSS ou client compromis. CORP same-origin sur flux pour
refuser l'incorporation cross-origin. Un seul aperçu actif par navigateur : nouveau
grant remplace le cookie et rend les anciennes URLs non autorisées. La révocation
et l'identité sont revérifiées à chaque nouvelle requête Range ; un flux déjà ouvert
n'est pas interrompu instantanément. Aucun cookie permanent, aucune migration DB,
aucun nouveau service, réseau local toujours requis. Aucun lien de partage n'est
converti en authentification média.
