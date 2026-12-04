# FR-F09 — sauvegarde locale chiffrée, restauration isolée

Restic est l'outil externe optionnel explicitement approuvé. Pas de bibliothèque
cryptographique maison, cloud, daemon ou installation automatique sur téléphone.
Le CLI ne remplace **jamais** une configuration/base de production. Aucune API
HTTP de sauvegarde sensible n'est exposée. Installation Android et budgets RAM/CPU
restent à vérifier sur Termux ; la recette paquet disponible n'est pas une preuve.

## Préparation opérateur

Installer Restic depuis une source de confiance sur le poste de recette. Utiliser
le Python de l'environnement backend. Préparer **hors checkout et NAS** des dossiers
absolus distincts, appartenant à l'utilisateur courant, sans liens, mode0700 :
`/chemin/prive/repo`, `/chemin/prive/work`, `/chemin/prive/keys` et un dossier source
configuration privé. Aucun dossier n'est créé implicitement par le CLI.

Créer de manière exclusive un fichier mot de passe aléatoire (au moins32octets,
maximum4096), mode0600 dans keys ; ne pas le passer dans la ligne de commande,
ni l'écrire dans Git/logs. En conserver une copie de récupération indépendante et
protégée : **sans mot de passe aucune récupération**. Le fichier doit être hors
sources, dépôt de code, dépôt Restic, workspace et NAS. Les fichiers `.env` et/ou
`config.toml` sources sont0600, ordinaires, sans lien, au plus1Mio chacun.
La base SQLite configurée via `PHONENAS_DATABASE_URL` doit être privée aussi.
Les parents sont contrôlés selon les règles du stockage privé existant.

## Opérations nommées

Depuis la racine du projet, utiliser par exemple :

```sh
PYTHONPATH=backend backend/.venv/bin/python scripts/config_backup.py init \
  --repository /chemin/prive/repo --password-file /chemin/prive/keys/password \
  --workspace /chemin/prive/work --config-directory /chemin/prive/config --confirm
```

Mêmes paramètres communs pour `backup`, puis `check` (lecture intégrale des données).
Copier l'identifiant exact64hex du résultat de backup pour restaurer :

```sh
PYTHONPATH=backend backend/.venv/bin/python scripts/config_backup.py restore \
  --repository /chemin/prive/repo --password-file /chemin/prive/keys/password \
  --workspace /chemin/prive/work --config-directory /chemin/prive/config \
  --snapshot IDENTIFIANT_64_HEX --destination /chemin/prive/recette-neuve --confirm
```

La destination doit être **absente**, hors sources/NAS/checkout/repo/workspace ;
son parent doit déjà être privé. Aucun écrasement. Après restauration : contrôler
les permissions, empreintes, `quick_check`, migrations/version et connexion
applicative sur **une copie isolée**, sans démarrer les tâches/réseau production.
Aucune bascule production n'est autorisée par ces commandes. Une future bascule
nécessite arrêt maîtrisé, accord explicite, sauvegarde préalable et rollback.

## Garanties et limites

- Snapshot SQLite natif cohérent incluant WAL, copies `.env`/`config.toml`, manifeste
  SHA256 ; pas de médias NAS ni du fichier mot de passe. Archive maximum64Mio.
- Restic chiffre/authentifie le dépôt ; mot de passe via descripteur hérité, aucun
  shell, environnement fournisseur réduit, cache désactivé, sortie bornée1Mio et
  délai120s par commande. Dépôt privé exclusivement local.
- Préinspection des fichiers Restic, extraction manuelle à liste blanche sans liens
  ni traversée ; tailles/empreintes et intégrité SQLite contrôlées.
- Maximum16 snapshots et256 entrées workspace ; pas de `forget/prune` automatique.
  Prévoir rétention manuelle séparée avec accord avant suppression. Espace libre
  contrôlé, sans garantie contre un autre processus consommant le disque ensuite.
- Reçus0600 requested/finished locaux, sans contenu secret ; un échec peut laisser
  une destination partielle ou un snapshot déjà créé. Inspecter les reçus et le
  dépôt avant retry ; jamais suppression/réparation automatique. Un check ne
  remplace pas une restauration testée.
- Les temporaires **en clair**, privés0700/0600, sont nettoyés en fin normale ; un
  crash brutal peut en laisser. Pas d'effacement sécurisé garanti sur flash.
  L'utilisateur Unix/Android de confiance peut lire sa propre mémoire et ses
  fichiers : ces protections ne créent pas une isolation contre le même UID.
- Ne pas modifier configuration ou base pendant la recette ; la cohérence SQLite
  n'est pas une transaction atomique entre tous les fichiers de configuration.
- Le verrou local ne coordonne que ce CLI ; les autres clients restent soumis aux
  verrous Restic. `/proc/self/fd`, permissions et ressources Android sont à tester.

Tests simulés = contrat, **pas preuve cryptographique**. Le test réel optionnel
local devient obligatoire en CI par présence préalable du binaire Restic.
Une réussite PC n'est ni une recette Android ni la preuve d'une sauvegarde externe
résistant à la perte physique du téléphone. J5 reste ouvert.
