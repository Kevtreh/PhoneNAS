# Livraison téléphone : interface connectée, sans mocks

Choix confirmés : **interface API existante**, pas migration de la démo enrichie ;
**aucun mock dans le paquet**, sources et fixtures conservées dans le dépôt.
L'interface connectée est plus simple : ce n'est pas la démo dont les valeurs auraient
été rendues réelles. Rapports/hotspot simulés ne sont pas substitués par des succès.
Leur absence ici reste un écart fonctionnel, pas une validation de production.

## 1. Préparer sur PC (aucun téléphone requis)

Depuis une révision propre et enregistrée :

```sh
cd frontend
npm ci
npm run lint
npm run typecheck
npm run build:phone
cd ..
python3 -m unittest discover -s scripts/tests -v
python3 scripts/phone_release.py
# Remplacer <revision> par le nom effectivement affiché (pas une commande littérale).
python3 scripts/verify_phone_release.py releases/phonenas-phone-<revision>.tar.gz
```

Si l’historique Git restauré ne référence pas les fichiers présents, ne pas attribuer
le code au commit de base : `python3 scripts/phone_release.py --working-tree`
produit explicitement une archive `-working-tree` avec `workingTreeSnapshot:true`.
Les empreintes du manifeste restent vérifiables mais il ne s’agit pas d’une release
Git propre. La CI sur une révision enregistrée utilise le mode strict par défaut.

`build:phone` ne suit que l'entrée connectée `index.html`, refuse toute importation
vers preview/tests, exclut le CSS de démonstration. Le paquet utilise une liste
fermée de chemins : backend runtime, migrations, frontend connecté, scripts de
préparation et docs ciblées. Pas de .env réel, DB, Git, tests, fixtures, node_modules,
venv, sources de démo ou service worker. Le vérificateur refuse extras, liens,
traversées, doublons, fichiers altérés et artefacts de démo. Limite64Mo.

Le SHA-256 voisin permet de contrôler le transfert (`sha256sum -c fichier.sha256`).
Ce n'est **pas une signature** : conserver la somme de référence côté PC de confiance.
Le manifeste interne contrôle les fichiers, sans garantir seul leur provenance.
Le paquet contient les sources Python : installation de dépendances encore requise,
ce n'est pas une image Android prévalidée ni une archive avec dépendances natives.

## 2. Transférer sans écraser l'installation existante

Aucune commande distante n'est exécutée par l'agent. Utiliser le moyen de transfert
approuvé, sans envoyer mots de passe/jetons en conversation. Copier archive et somme
vers un nouveau répertoire privé Termux. Vérifier la somme depuis une référence de
confiance et le contenu avant extraction. Le script vérifie une archive **sans extraire**.
Ne jamais extraire une archive non vérifiée sur une installation en service.

Extraire seulement dans un dossier neuf : le nom racine est versionné. Ne pas utiliser
le répertoire du hotspot/routeur/nginx existant. Conserver l'ancienne release et la
sauvegarde cohérente de sa DB privée hors archive. Le paquet ne contient aucune base.

## 3. Dépendances — actions manuelles avec accord

Python doit être présent pour vérifier le paquet. Termux/Termux:API doivent avoir
des signatures compatibles. Lire FAISABILITE_TERMUX.md pour Pydanticv2/Argon2id et
les bibliothèques natives ; aucun remplacement par Pydanticv1/scrypt n'est prévu.

Depuis le dossier extrait :

```sh
python scripts/verify_phone_release.py .
bash deploy/termux/install.sh
```

Le script refuse un environnement non-Termux et un venv existant. Il demande un
« oui » explicite avant installation des paquets/venv. Il ne fait ni `pkg update`,
ni migration, ni bootstrap, ni activation runit/nginx, ni wake-lock/permission Android.
Ne pas le relancer dans la release modifiée : le vérificateur refuse les fichiers
ajoutés(.env/venv). Vérifier de nouveau l'archive d'origine pour comparaison.

## 4. Configuration privée production

Créer `backend/.env` depuis `deploy/termux/production.env.example` avec permission600.
Générer un secret directement dans le fichier privé, **sans l'afficher** :

```sh
python - <<'PY'
from pathlib import Path
import os
import secrets
source = Path('deploy/termux/production.env.example').read_text()
source = source.replace('PHONENAS_SECRET_KEY=\n', 'PHONENAS_SECRET_KEY=' + secrets.token_urlsafe(48) + '\n')
fd = os.open('backend/.env', os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
with os.fdopen(fd, 'w') as stream:
    stream.write(source)
PY
```

Création exclusive : ne remplace pas un secret existant. Ne jamais publier cette
release modifiée, la DB, la configuration TOTP ou le mot de passe de bootstrap.
Les flags mutateurs et connecteurs externes sont désactivés par défaut. Pas de
racine NAS, service géré, notification, cible réseau ou tâche de purge préremplie.
`config.toml` historique n'est pas livré : le runtime actuel lit `PHONENAS_*` via
`backend/.env` et l'environnement effectif, pas ce TOML.

## 5. Base et compte — validation locale obligatoire

Base neuve seulement, après lecture des migrations :

```sh
cd backend
.venv/bin/alembic upgrade head
.venv/bin/python -m app.bootstrap
cd ..
```

Pour une base existante : ne pas exécuter ces étapes sans arrêt/sauvegarde cohérente
et accord. Schéma courant0020 ; Alembic reste l'unique moteur de migration. Préparer
TOTP selon SECURITE_PHASE4.md si la politique l'exige. Les saisies sont locales et
masquées ; ne jamais passer le mot de passe en argument ni partager des captures.

## 6. TLS et premier lancement — pas d'activation automatique

Le cookie refresh est Secure en production : **ne pas supprimer Secure ni passer
l'environnement en development pour contourner TLS**. Adapter une copie de
`deploy/nginx/phonenas-phone.conf` avec certificat de confiance et chemins réels.
Exemple limité à loopback127.0.0.1:8443 ; certificat et clé absents volontairement.
Le chemin `~/phonenas/current` est une convention à configurer manuellement, pas
un lien créé par le paquet. API mono-worker127.0.0.1:8000, proxy API/SSE même origine.
Ne pas exposer ce bloc sur le LAN/Internet ni modifier nginx existant sans accord.
Vérifier la configuration avec nginx -t dans la configuration choisie avant tout
reload autorisé. L'ancien exemple HTTP8090 n'est pas le modèle production livré.

Démarrer l'API **au premier plan**, sans service permanent :

```sh
bash deploy/termux/start-api.sh
```

Le script refuse .env absent/symlink/mode non600, venv absent ou configuration
non-production/secret court. Il ne migre rien, ne crée pas d'utilisateur, ne touche
pas au réseau. TLS/nginx doivent être activés séparément et avec accord pour
permettre la connexion navigateur. N'activer aucun ancien collector/scheduler
placeholder : collecte et scheduler sont déjà intégrés au lifespan API.

Utiliser une **nouvelle origine HTTPS privée** dédiée au NAS. Ne pas réutiliser
l'origine de démo Vercel ni son service worker ; un ancien worker peut servir un
cache malgré le nouveau serveur. Si l'origine a déjà hébergé un worker, fermer
les onglets et retirer localement son worker/cache, ou choisir une nouvelle origine.
Aucun script de la release ne nettoie automatiquement des caches d'autres applis.

## 7. Recette téléphone encore requise

Connexion/logout/refresh/TOTP/RBAC, collecte et lacunes sans zéro fictif, SSE et
reconnexion, permissions Android, compilation des dépendances, stabilité et budgets
RAM<150Mo/CPUidle<5%. Tester des actions uniquement sur racines/services autorisés.
Les API non activées doivent rester indisponibles/refusées, jamais remplacées par
un mock. F07backend et E08 restent leurs réserves connues, sans service inventé.

**Prêt à transférer/préparer** ne veut pas dire **installé ni certifié sur téléphone**.
Aucun test matériel, TLS terrain, hotspot, MikroTik ou envoi de notification n'a été
réalisé par cette préparation. Les sources de démo et tests ne sont pas supprimées
du dépôt ; seule la release téléphone les exclut, conformément au choix utilisateur.

## Retour arrière

Arrêter seulement le processus API lancé pour l'essai. Conserver l'ancienne release
et sa DB sauvegardée. Ne pas lancer de downgrade Alembic destructif ni restaurer sur
une DB en cours d'utilisation. Le retour à l'ancien code après migration peut
nécessiter restauration de la sauvegarde cohérente avec accord. Le paquet ne
modifie aucun lien current, unité runit ou configuration réseau automatiquement.

## Connexion et gestion des utilisateurs — rôle unique

Route `/login` dédiée ; tous les comptes sont administrateurs et peuvent gérer les
autres utilisateurs. Création, liste et désactivation/réactivation sont intégrées
à la console après connexion. Pas d’inscription publique ni de compte par défaut.
La migration0020 convertit **tous les comptes existants**, même inactifs, au rôle
admin (les inactifs restent inactifs) et révoque toutes les sessions. Sauvegarder
avant migration et vérifier la liste des comptes autorisés ; aucun changement de
base réelle n’a été exécuté ici. Les anciens rôles sont refusés à la création/API.
L’auto-désactivation est interdite pour conserver au moins un administrateur actif.

« Rester connecté » est décoché par défaut : cookie de session navigateur ; coché :
cookie persistant jusqu’à la durée configurée (30jours par défaut). Le choix est
conservé lors de la rotation du refresh. La durée serveur est bornée et non prolongée
par la rotation. Les navigateurs qui restaurent leurs sessions peuvent conserver
un cookie de session : utiliser Déconnexion sur un appareil partagé. Jeton access
en mémoire seulement, refresh HttpOnly/SameSiteStrict/Secure en production ; aucun
mot de passe/token en localStorage. La console tente une restauration au chargement.
L’ancienne archive livrée avant cette modification ne contient pas ce changement.

## Fermeture logicielle des réserves de livraison

Le runtime et le backend de build Python sont désormais épinglés avec hashes dans
`backend/requirements.lock`, produit depuis pyproject.toml et build-requirements.in.
L’installateur installe ce lock puis le projet sans dépendances supplémentaires ni
build isolation. Ne pas contourner un échec de hash ou substituer des versions sur
le téléphone. Ce lock résolu sur Python3.11/Linux doit encore être validé sur Android
(roues natives ou compilation des sources signées par leur hash). Il ne verrouille
pas le compilateur/Rust/paquets système Android ni l’outillage de build transitif des
sdist : ce n’est pas une garantie de reproductibilité binaire sur Android.
Ne pas mettre à jour le pip système Termux via pip : employer les mises à jour Termux
approuvées puis contrôler la version effective dans le venv. Aucun ancien pip n’a été
mis à jour sur le téléphone ici ; seule la venv PC isolée a été corrigée/auditée.

Le build téléphone écrit une empreinte des sources/configs frontend. Le packaging
refuse désormais un dist-phone périmé ; refaire build:phone après tout changement
frontend. L’intégrité ne remplace toujours pas la confiance dans la somme d’origine.
Les sessions utilisent un refresh partagé par onglet, sérialisé par Web Locks entre
onglets compatibles, avec timeout10s et renouvellement préventif30s. Sans Web Locks,
la protection est par onglet seulement ; recette multi-onglets/veille mobile requise.

### Recette matériel à consigner AVANT décision GO

Sans transmettre de secret ni modifier le hotspot/routeur, noter : modèle Android,
version Termux/Python, versions des paquets natifs, résultat installation verrouillée,
origine HTTPS et confiance certificat, permissions Termux:API et limitations capteurs.
Sur base d’essai/sauvegarde : migrations, liste des comptes autorisés, login/TOTP,
rester connecté décoché/coché, rechargement, deux onglets, expiration/veille/reprise,
logout/révocation et désactivation. Vérifier SSE/historique et absence≠zéro.
Mesurer RAM/CPU au repos après stabilisation (durée/fenêtre/outils à noter) et comparer
à150Mo/5%. Vérifier NAS seulement sur un répertoire d’essai approuvé et rollback sans
restaurer sur une DB ouverte. Ne pas déclarer PASS les étapes non exécutées.
Accès physique/SSH et décision explicite sur TLS/service existant nécessaires pour
ces opérations ; aucun accès utilisable ni accord de changement réseau ciblé acquis ici.
