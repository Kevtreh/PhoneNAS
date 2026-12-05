# Installation Termux — procédure à exécuter ultérieurement

**Non exécutée sur le Pixel par l’agent.** La validation mock ne remplace pas
cette recette. Ne pas activer sur le téléphone qui assure le hotspot avant
sauvegarde et accord pour le créneau de test. Ne modifier ni routeur, ni NAT,
ni pare-feu, ni services existants.

## Préparation hors téléphone

1. Exécuter `python3 scripts/validate.py` (venv backend et `npm ci` préalables).
2. Construire le frontend sur PC, transférer le dépôt et `frontend/dist` ; exclure
   `.git`, `.env`, les bases, `.venv`, `node_modules` et les caches.
3. Lire les risques natifs dans `FAISABILITE_TERMUX.md`. Python 3.14 Android n’a
   pas été validé par les mocks Linux : la compilation Pydantic/Argon2 peut échouer.

## Sur le téléphone (actions manuelles, avec accord)

- Paquets et venv : voir `deploy/termux/install.sh`, lire avant exécution.
- Termux et Termux:API doivent provenir de sources compatibles/signées de façon
  compatible ; accorder uniquement les permissions utiles. Installer le CLI ne
  suffit pas. Tester `termux-battery-status` avec un délai maximum de 5 secondes.
- Dans `backend/` : créer `.env` privé (permissions 600), définir le secret
  aléatoire, l’environnement production et le chemin de base. Ne jamais partager
  `.env`, les cookies, les jetons, ou les commandes contenant le token Telegram.
- Base neuve : `alembic upgrade head`, puis `python -m app.bootstrap` (saisie masquée).
  Base existante : arrêt et sauvegarde cohérente avant migration ; restauration
  de cette sauvegarde en cas de retour arrière, pas de downgrade destructif.
- Faire un essai au premier plan : `uvicorn app.main:app --host 127.0.0.1 --port 8000 --workers 1`.
  L’accès navigateur nécessite le proxy HTTPS (cookie Secure en production).
- N’activer que **phonenas-api** lorsque prêt : la collecte est actuellement une
  tâche intégrée au lifespan API. Les unités collector/scheduler sont des anciens
  placeholders, **ne pas les activer**, leurs modules autonomes n’existent pas.
  Pas de double collecteur, pas de workers multiples.
- Lire et adapter la configuration nginx sans écraser celle qui existe. Aucun
  reload, lien runit ou ouverture de port n’est exécuté par la validation PC/mock.

## Configuration facultative

`PHONENAS_SUPERVISED_SERVICES` : tableau JSON de noms runit explicitement autorisés,
au plus 8 (exemple sans nom de service de production : `[]`). Seule l’action
`sv status` est disponible. Aucune action start/stop/restart dans ce lot.

Telegram : variables privées `PHONENAS_TELEGRAM_BOT_TOKEN`,
`PHONENAS_TELEGRAM_CHAT_ID`, seuil `PHONENAS_TEMPERATURE_THRESHOLD` (60 °C par défaut).
La validation utilise MockTransport : aucune livraison réelle attestée. Ne pas
activer les logs HTTP détaillés : les URL Telegram contiennent le token du bot.
L’alerte attend 15 minutes entre deux tentatives, y compris en échec.

## Recette matérielle restante

- Installation réelle des dépendances ; migrations et login depuis le navigateur.
- Comparer RAM, CPU, disque et batterie avec les outils Android ; sources interdites
  doivent apparaître indisponibles, jamais zéro. Vérifier SSE et reconnexion.
- Confirmer `sv status` uniquement sur les noms choisis, sans action sur le hotspot.
- Tester réception Telegram avec une règle de test maîtrisée, pas en chauffant le téléphone.
- Mesurer RAM <150 Mo et CPU repos <5 %, autonomie, écritures et reprise après panne.
- Essai longue durée requis pour la stabilité ; mocks non recevables comme preuve.

## Actualisation Phase 2 — ne pas activer par défaut

Le module d'actions runit existe maintenant derrière un flag désactivé et une
liste blanche distincte : voir `ADMINISTRATION_SERVICES.md`. La mention historique
« seule l'action sv status est disponible » décrit l'état précédent ; au repos,
la configuration par défaut conserve ce comportement lecture seule. N'activer ni
les mutations ni un service de production sans accord dédié. Aucun de ces réglages
n'a été appliqué au téléphone.

Schéma actuel : 0004. L'API reste mono-worker, collecte intégrée. Les anciennes
unités collector/scheduler restent à ne pas activer. Les volumes supplémentaires,
la cible de latence TCP et les services supervisés sont tous configurés localement ;
aucun hôte de production ni chemin supplémentaire n'est prérempli.

## Actualisation maintenance Phase 2 — schéma 0006

Lire `MAINTENANCE_PHASE2.md` avant toute configuration. Nettoyage et tâches
périodiques restent désactivés, racines et sources de logs vides par défaut.
Ne pas utiliser de répertoire partagé/NAS comme racine de nettoyage ; aucune
suppression ou installation sur Pixel n’a été effectuée par ce lot. Les primitives
openat/O_NOFOLLOW ont été testées sur Linux uniquement, pas Android.

Le scheduler est maintenant une boucle intégrée au lifespan API, pas un daemon
runit autonome : l’ancien script `phonenas-scheduler/run` reste un placeholder à
ne pas activer, même si `app.scheduler` existe. Pas de lien runit ni de changement
nginx/réseau exécuté. Les paramètres de profils ne modifient pas les réglages CPU
Android. Les jobs de purge demandent sauvegarde préalable et accord pour la base
concernée avant activation sur une instance existante.
