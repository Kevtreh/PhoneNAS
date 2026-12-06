# Analyse avant livraison — 2026-11-30

## Verdict

**NO-GO pour une livraison téléphone déclarée prête pour la production.** Le logiciel peut poursuivre une recette contrôlée, mais les preuves actuelles ne justifient pas une certification Android ou l’activation de services/réseaux réels.

**Démo : publication déjà réussie**, commit `970a6e0`, Vercel `dpl_HR281byyKdXkYMrdTApTRaU8rKYG` READY/PROMOTED, CI `47669932593` SUCCESS. Ce résultat ne valide ni l’API téléphone ni les modifications locales de connexion.

Revue de l’état local de la branche `arena/d03b1620-phonenas`, HEAD `34b1c3a` avec modifications téléphone non committées. Analyse statique et contrôles logiciels ; aucun téléphone, routeur, nginx existant ou base réelle modifié. Date de référence du rapport : date fournie par l’environnement de session ; les horodatages système/outils ne constituent pas une certification de date terrain.

## Résultats vérifiés pendant cette revue

| Contrôle | Résultat et limites |
|---|---|
| Frontend : ESLint, TypeScript, Prettier | PASS |
| Suite frontend complète | **202 tests, 43 fichiers PASS**, 181,72 s ; avertissements React `act` dans les tests démo et Dashboard, non bloquants mais à nettoyer |
| Build téléphone | PASS, 125 modules ; JS349,52kB/109,59kB gzip ; CSS9,91kB/2,53kB gzip |
| Build démo + contrôle PWA | PASS, 9 entrées statiques ; ne prouve pas le rendu visuel sur appareil |
| Audit npm | 0 vulnérabilité signalée au moment du contrôle |
| Ruff backend / mypy | PASS ; mypy53sources |
| Tests packaging | 6 PASS ; syntaxe bash install/start PASS |
| Audit Python installé localement | **ÉCHEC** : 21 entrées signalées, dont doublons, sur2paquets (`pip23.0.1`, `setuptools66.1.1`). Ne signifie pas21 vulnérabilités distinctes dans l’application |
| Backend complet | Dernière exécution dans le lot précédent : PASS,2skips, couverture86,49%. Non réexécuté pendant cette revue ; résultat historique, pas nouvelle mesure |
| Migration0019→0020 | Lot précédent : test sur SQLite temporaire PASS, rôles convertis/sessions révoquées. Aucune exécution Android |
| Archives existantes | Intégrité interne PASS pour les2archives. Le paquet initial diffère du runtime courant sur8chemins ; le paquet `releases/login-single-role/...` correspond aux fichiers collectés actuels (0différence) |

L’audit Python porte sur le venv local de développement, pas un environnement Termux installé. Le paquet propriétaire local n’est pas audité sur PyPI ; sa sécurité relève de la revue et des tests. Les autres dépendances installées n’ont pas de signalement retourné par cet audit, ce qui n’est pas une garantie d’absence de faille.

## Réserves prioritaires

### B01 — Haute : absence de release téléphone liée à une révision propre

**Preuve :** `git status --short` montre modifications et nouveaux fichiers pour auth, comptes, migration0020, installateur, build et vérification de release. HEAD contient les correctifs démo, pas tous ces travaux. Les archives portent honnêtement `workingTreeSnapshot:true`.

**Risque :** réinstaller depuis Git ne reproduit pas le téléphone ; la CI distante réussie pour la démo ne teste pas le nouvel état téléphone.

**Critère de fermeture :** enregistrer le lot téléphone sur la branche actuelle après revue, lancer la CI complète sur son SHA, construire depuis ce checkout propre, publier manifeste et somme exacts. Pas de push sur main ni changement de branche nécessaire. La divergence de restauration Git a été résolue ; ce qui reste est un lot local non enregistré, pas un historique irrécupérable.

### B02 — Haute : outillage Python local vulnérable

**Preuve :** `pip-audit --vulnerability-service pypi` échoue sur pip et setuptools. L’installateur Termux fait `pip install .` sans contrôler leur version/audit au préalable.

**Risque :** chaîne d’installation exposée ; ne pas annoncer « audit sécurité entièrement vert ». L’exposition runtime de l’API n’est pas démontrée par ces seuls signalements.

**Critère de fermeture :** mettre à niveau les outils dans un environnement isolé compatible (en respectant la gestion de pip par Termux, sans remplacer aveuglément ses paquets système), réexécuter l’audit et documenter les versions réellement utilisées. La CI historique emploie une préparation différente ; son succès ne blanchit pas ce venv local.

### B03 — Haute : installation Python non reproductible

**Preuve :** `backend/pyproject.toml` utilise des plages de versions, y compris build-system hatchling sans version ; aucune liste verrouillée de dépendances natives Android n’est livrée.

**Risque :** deux installations peuvent résoudre des versions différentes ; compilation pydantic-core/Argon2/greenlet non prouvée sur le téléphone.

**Critère de fermeture :** établir les dépendances résolues et auditées pour la cible Android, contraindre l’installation avec une stratégie documentée, puis tester dans un venv neuf sur cette cible. Ne pas remplacer Pydanticv2/Argon2id pour contourner les difficultés.

### B04 — Haute : configuration TLS et recette Android absentes

**Preuve :** exemple nginx loopback8443 avec chemins/certificats à adapter ; cookies Secure en production ; NAS et actions sensibles désactivés par défaut ; aucune installation physique dans cette session.

**Risque :** login/refresh inutilisables sans origine HTTPS correctement approuvée, permissions et fournisseurs Android non vérifiés. Budgets RAM<150Mo et CPUidle<5% non mesurés.

**Critère de fermeture :** avec accord distinct, config privée, certificat de confiance, sauvegarde/base, recette auth/TOTP/SSE/NAS autorisé, permissions et mesures de ressources. Ne pas désactiver Secure ni ouvrir au LAN automatiquement.

### R05 — Moyenne : robustesse de restauration/renouvellement des sessions

**Preuve statique :** `Dashboard.tsx` déclenche refresh au montage et lors d’un401 du flux ; pas de timeout dédié à la restauration. `main.tsx` active StrictMode ; la rotation est à usage unique côté serveur.

**Risques à reproduire, pas bugs confirmés :** attente longue si la restauration ne répond pas ; concurrence entre onglets, remontages ou développement StrictMode pouvant provoquer une rotation perdue ; connexion SSE déjà ouverte ne constitue pas un mécanisme de renouvellement proactif pour tous les autres panneaux.

**Critère de fermeture :** tests restauration lente/avortée, reconnexion multi-onglets, fermeture navigateur et expiration réelle des jetons ; stratégie de renouvellement centralisée si les scénarios échouent. Les tests actuellement verts ne couvrent pas toute cette matrice navigateur réelle.

### R06 — Moyenne : provenance des assets compilés dans le packaging

**Preuve :** `phone_release.py` exige un Git propre en mode strict mais consomme un `dist-phone` ignoré par Git. Le manifeste frontend et les chemins sont vérifiés ; le script ne reconstruit pas lui-même les assets et ne les lie pas à un hash des sources frontend.

**Risque :** une archive peut associer un backend récent à un build frontend ancien tout en passant son intégrité. SHA256 prouve l’intégrité, pas l’authenticité ni la fraîcheur.

**Critère de fermeture :** construire et archiver dans le même job propre (prévu par la CI locale modifiée, non exécutée distante), ou ajouter une preuve de provenance du build. Écarter l’ancienne archive initiale pour la prochaine livraison, sans suppression destructive.

## Sécurité et choix fonctionnels examinés

- Choix utilisateur explicite : tous administrateurs, y compris gestion des autres comptes. Migration0020 élève tous les anciens rôles, même ceux des comptes inactifs (qui restent inactifs), et révoque toutes les sessions. **Revoir la liste des comptes avant application** : élévation volontaire, pas vulnérabilité cachée ni migration déjà effectuée.
- Création/modification exposent uniquement le rôle admin ; pas d’inscription publique. Auto-désactivation interdite : un acteur valide reste actif après chaque opération de ce type. Authentification, vérification des droits côté serveur, audit et révocation conservés.
- Argon2id, access court et refresh révocable conservés. « Rester connecté » contrôle la persistance du cookie et survit à sa rotation ; aucun jeton dans localStorage. Sans option, certains navigateurs restaurent malgré tout leurs cookies de session : ne pas promettre une déconnexion garantie à la fermeture.
- Le refresh reste borné par sa date d’expiration serveur ; cocher rester connecté ne signifie pas une session illimitée.
- Gestion utilisateurs : liste/création/désactivation/réactivation présentes. Pas de suppression physique, pas d’écran de réinitialisation du mot de passe ajouté ; modification du mot de passe possible côté API. À confirmer si l’utilisateur attend ce périmètre supplémentaire.
- Interface connectée plus simple que la démo. Les corrections de graphiques/jauges concernent la démo ; le téléphone possède notamment `HistoryChart` distinct, avec points et échelle automatique. **Ne pas présenter les deux interfaces comme identiques.**
- Les fonctions backend absentes et réserves E08/F07 ne sont pas résolues par le packaging. Matériel REPORTÉ et fonctionnalités logicielles incomplètes restent des statuts distincts.
- Archive allowlistée sans .env réel, DB, démo, tests, service worker ni unités collector/scheduler placeholders. La vérification d’intégrité ne remplace pas une signature de provenance de confiance.

## Décision et plan de fermeture

1. Corriger outillage/dépendances et terminer les contrôles de sessions/provenance du build.
2. Enregistrer le lot téléphone complet, puis obtenir une CI verte sur son SHA exact.
3. Produire une nouvelle archive depuis ce SHA propre, avec somme de transfert de confiance ; remplacer les liens de livraison de référence, sans effacer les anciennes preuves.
4. Avec accord pour le téléphone seulement : sauvegarde, revue comptes puis migration/config privée/TLS et installation contrôlée.
5. Recette navigateur/mobile/Android et budgets, puis décision GO documentée. Retour arrière fondé sur sauvegarde cohérente, pas downgrade destructif improvisé.

**Analyse terminée ; livraison production non validée.** Aucun correctif automatique ni mise à jour d’outillage appliqué pendant cette analyse. La démo publiée reste disponible ; cette revue n’a ni redéployé Vercel ni exposé l’API réelle.

## Addendum — corrections appliquées, 2026-11-30

Les constats ci-dessus restent l’historique de l’audit, pas l’état définitif.
- B02 : outillage de la venv PC mis à niveau ; audit installé sans vulnérabilité connue. Aucun pip système Android modifié.
- B03 : lock Python versions+hashes incluant hatchling, installation sans résolution supplémentaire du projet, testé en venv Linux neuve avec pip check/import runtime PASS ; lock audité sans signalement. **PARTIEL cible Android** : compilation/outillage système et builds de sdist transitifs restent à contrôler sur la cible.
- R05 : single-flight partagé, timeout10s, Web Locks inter-onglets compatibles et renouvellement30s implémentés ; tests chevauchement/timeout/retry/réponse invalide/verrou PASS. **PARTIEL navigateur terrain** : veille Android et navigateurs sans Web Locks non certifiés.
- R06 : build lié à l’empreinte sources/configs ; packaging refuse un build périmé et CI assemble dans le même job. Test négatif dédié PASS.
- B01 : lot complet en cours d’enregistrement/validation CI ; résultat final à consulter dans SUIVI_PROJET.md, pas d’anticipation de succès ici.
- B04 : checklist opérationnelle de recette ajoutée ; **BLOQUÉ sur preuve matérielle** tant que téléphone/TLS/permissions/mesures RAM-CPU ne sont pas accessibles. Pas de verdict GO terrain automatique à partir de tests PC.

### Résultat de fermeture logiciel

Commit téléphone **4be0019b54c2a5244ac5af40f0a381e1cd01d80c**, CI **47673680048 SUCCESS**
(frontend/backend/audit/phone-release). B01 fermé pour cette révision ; B02 fermé
pour le venv PC audité ; R06 fermé pour la chaîne build/package CI avec empreinte.
Archive de référence : artifact `phonenas-connected-phone` de cette CI, également
publié dans GitHub Actions. Son téléchargement local a échoué (EOF stockageAzure) :
pas de comparaison binaire locale revendiquée. L’archive locale vérifiée du même
SHA propre est `releases/validated/phonenas-phone-4be0019b54c2.tar.gz`.
Backend local354PASS2SKIP/couverture86,49%. Ce résultat remplace l’état « en cours »
de l’addendum, sans effacer l’historique de l’audit.

**GO recette contrôlée du paquet ; NO-GO production terrain maintenu** tant que
B03Android/R05navigateur terrain/B04TLS-permissions-RAM-CPU ne sont pas validés sur
le téléphone. Aucun accès matériel utilisable établi pendant cette fermeture.
