# Phase 2 — actions de services (premier lot)

## État et sécurité par défaut

Implémenté et testé **sur PC avec runners mockés**. Aucun ordre `sv` de mutation
n'a été lancé sur le téléphone ou dans la sandbox de développement. Ce module
ne constitue pas l'achèvement de toute la Phase 2.

- Les actions sont **désactivées par défaut**.
- `PHONENAS_SUPERVISED_SERVICES` autorise seulement les lectures d'état.
- `PHONENAS_MANAGED_SERVICES` est une liste distincte des noms gérables (8 maximum,
  uniques, 1–64 caractères ASCII alphanumériques/tirets, premier caractère alphanumérique).
- `PHONENAS_SERVICE_ACTIONS_ENABLED` doit être activé explicitement sur l'instance
  concernée avant toute mutation. Ne pas configurer les services de production,
  hotspot, DNS ou réseau sans autorisation dédiée. Aucun service n'est prérempli.
- N'exposer que des services dédiés de test pour la première recette réelle.
  Le dashboard ne montre les boutons que pour les services supervisés et gérables,
  aux opérateurs/admins. Le serveur impose ces restrictions indépendamment de l'UI.

## Contrat API

`POST /api/v1/services/{name}/actions`, Bearer requis, rôle admin ou operator :

```json
{"action": "restart"}
```

Seules `start`, `stop`, `restart` sont acceptées ; champs supplémentaires refusés.
Aucun chemin, option, argument ou commande libre n'est transmis depuis le client.
Mapping interne : `sv -w 1 up NAME`, `sv -w 1 down NAME`,
`sv -w 1 restart NAME`, suivi d'un `sv status NAME` pour confirmer l'état attendu.
Pas de shell. Deadline externe 5 s, délai du runner 2 s par sous-processus.
Une réponse 502 signifie que l'état attendu n'a pas été confirmé, pas qu'aucun
effet n'a eu lieu. Toujours vérifier le service avant de réessayer.

## Audit et limitation

- Audit `requested` **commité avant la commande** : panne de cette écriture =
  aucune exécution. Résultat `ok`, `failed` ou `cancelled` enregistré séparément.
- Cible, compte, IP de connexion et horodatage sont des champs structurés ;
  stdout/stderr et secrets de service ne sont pas renvoyés dans la réponse.
- Au plus 3 tentatives (toutes actions confondues) par service en 600 s, y compris
  les échecs. Budget en mémoire **et** contrôle des intentions persistées dans
  l'audit : un redémarrage de l'API ne remet pas le budget durable à zéro.
- Une action simultanée sur le même service est refusée (409), pas mise en file.
- Aucun auto-redémarrage n'est déclenché. L'auto-réparation FR-B05 reste à construire.

## Limites opérationnelles et retour arrière

Un seul worker/une seule instance sont supportés ; le verrou est local au processus.
Un arrêt brutal peut laisser uniquement l'intention d'audit, sans résultat final.
Une panne d'audit après l'effet externe ne peut pas annuler la commande runit.
Ne pas gérer le processus API lui-même via cette interface : son arrêt empêcherait
la confirmation et la consignation du résultat. Le blocage réseau ou service
existant doit rester sous contrôle manuel pendant la recette.

Retour arrière sans commande réseau/service : remettre les actions désactivées et
vider la liste gérable, puis redémarrer l'API pendant le créneau approuvé. Ne pas
utiliser le retour arrière comme prétexte à relancer un service de production.
Les changements de schéma restent additifs (0004 pour événements/IP) ; sur une base
existante, sauvegarde cohérente avant migration et restauration si nécessaire.

## Preuves

`python3 scripts/validate.py` : tests API ASGI/SQLite et tests UI jsdom/fetch mock.
Cas couverts : flag désactivé, liste blanche, rôle lecteur refusé, mapping des trois
actions, champs/commandes arbitraires refusés, deadline/échec, audit préalable
indisponible, annulation, concurrence, budget après recréation du moteur, confirmation
UI et absence de boutons lecteur. Ces tests ne valident ni runit Android ni
l'effet d'une commande réelle ni le comportement multi-instance.

## Complément v0.2.0 — déclaration sans code (FR-B08)

Les paragraphes ci-dessus décrivent le premier lot historique. L'auto-réparation
FR-B05 est désormais implémentée (voir `MAINTENANCE_PHASE2.md`) et reste off sans
opt-in distinct ; elle ne résulte jamais du seul ajout d'un nom supervisé.

Sur une instance de test, préparer dans l'environnement privé de l'API :

```dotenv
PHONENAS_SUPERVISED_SERVICES=["nouveau-worker"]
PHONENAS_MANAGED_SERVICES=[]
PHONENAS_SERVICE_ACTIONS_ENABLED=false
```

Après redémarrage de l'API dans un créneau autorisé, `nouveau-worker` apparaît dans
la supervision et ses transitions sont suivies, sans modification Python/TypeScript.
Le service runit doit déjà exister ; PhoneNAS ne crée pas de scripts ou de commandes.
La configuration est validée au démarrage : maximum huit noms uniques, alphabet
ASCII alphanumérique/tiret, premier caractère alphanumérique. Une erreur refuse le
démarrage plutôt que d'accepter une cible ambiguë. L'absence de permissions produit
un état inconnu, pas un état arrêté. Les noms ne sont pas des chemins.

Ajouter un service supervisé n'autorise ni actions, ni auto-réparation, ni logs.
Chacune de ces capacités a sa propre configuration/whitelist. Retirer le nom puis
redémarrer l'API annule sa supervision future ; les événements historiques sont
conservés. Ce dépôt ne modifie aucune configuration de production automatiquement.
