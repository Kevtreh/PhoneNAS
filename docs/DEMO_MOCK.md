# Démonstration statique PhoneNAS

## Périmètre demandé

La livraison démo exclut les vérifications physiques téléphone/PC. Elle ne
certifie pas Termux, les performances, TLS/VPN, les services ou le réseau réels,
ni les 72h/7jours. Ne pas réinterpréter les phases opérationnelles comme terminées.

L'entrée **preview.html** utilise exclusivement `src/preview/Demo.tsx`, distincte
de l'application connectée. Aucune API, fetch, EventSource, WebSocket, télémétrie,
compte, clé ou base distante. Données synthétiques en mémoire ; rechargement = reset.
Aucun mot de passe à saisir. Les fichiers téléchargés sont générés localement.

## Parcours de test

1. Vue d'ensemble/Monitoring : métriques fictives, courbe, choix de période, CSV.
2. Services : démarrer/arrêter, redémarrage et journal simulés.
3. Fichiers : chercher, parcourir un dossier, ajouter un exemple synthétique,
   aperçu textuel, téléchargement, partage simulé, corbeille/restauration.
   Aucun téléversement personnel ni lien de partage réel.
4. Alertes : ajouter une notification de test, acquitter ; aucun transport envoyé.
5. Sécurité : introduire un port inattendu, changer politique2FA fictive, révoquer
   une session, créer snapshot et simuler restauration ; aucun chiffrement exécuté
   par cette démo (la recette Restic backend reste distincte).
6. Réseau : clients DHCP/hotspot fictifs, exemple de voucher, rapport **texte**.
   Aucun compte MikroTik ni droits routeur ; PDF/e-mail non implémentés dans la démo.
7. Maintenance : profil, aperçu nettoyage, optimisation et planification simulés.
8. Bouton EN/FR : navigation et libellés principaux traduits ; les noms/fichiers,
   données historiques et certains formats d'unités restent des exemples français.

Les actions physiques sont des scénarios visuels, pas des implémentations de
fournisseurs de production. PWA installable/cache hors-ligne non livré dans ce lot.
L'indicateur hors-ligne reflète le navigateur, pas une garantie de rechargement sans
réseau. Les journaux sont synthétiques et limités en mémoire.

## Construction et déploiement

`cd frontend && npm ci && npm run build:preview`

Sortie `frontend/dist-preview`, règles `frontend/vercel.preview.json`. La CSP
interdit les connexions réseau, formulaires et frames distantes. Aucune source
sensible/backend n'est publiée dans le dossier statique.

Projet Vercel dédié `phonenas-mock-demo`. La liaison GitHub Vercel n'étant pas
installée, le déploiement peut être construit depuis l'archive **publique** d'un
commit exact du dépôt, téléchargée pendant le build Vercel, sans jeton GitHub ni
secret. Ne pas utiliser cette méthode pour un dépôt privé. Pas de service permanent
ou Supabase. Les builds ne publient que dist-preview. Aucun déploiement automatique
lié aux pushs. Les protections d'accès Vercel du compte sont conservées.

Rollback : redéployer l'ancien commit démo depuis Vercel ; aucun état serveur à
migrer. Ne pas appliquer les règles de démonstration à l'application production.

## Livraison déployée

- URL : https://phonenas-mock-demo.vercel.app
- Commit applicatif : `149b974774ae2665e985b0429cdaa49a0114c63b`.
- Déploiement : `dpl_Bwp1BYyQYkKmMRK4XDYQHWfcsKHH`, READY/PROMOTED.
- Offre Hobby ; projet dédié, pas production NAS. Aucune intégration Git activée.
- Bootstrap distant : archive codeload du commit ci-dessus, extraction dans le
  workspace jetable du build Vercel, `cd frontend && npm ci && npm run build:preview`,
  copie `dist-preview/preview.html` vers `dist-preview/index.html`.
- CSP active dans HTML ; le modèle d'en-têtes HTTP `vercel.preview.json` n'a pas
  été chargé par ce bootstrap. Ne pas prétendre à une recette des en-têtes serveur.
- URL récupérée avec succès via fetch_page : titre et métriques fictives rendus.
  Aucun test matériel ou navigation humaine n'est déduit de cette récupération.

## Refonte Drive (inspiration ergonomique BeDrive)

Le module Fichiers de la démo utilise désormais `FileWorkspace.tsx`, sans assets,
code ou marque BeDrive. Navigation Mes fichiers/Récents/Favoris/Partagés/Corbeille,
vrais parents enfants synthétiques, fil d'Ariane, grille/liste, recherche dans la
vue, filtre type et tri nom/date/taille. Les dates sont fictives.

Menus d'actions explicites utilisables sur mobile : renommage (validation noms et
collisions), déplacement (refus cycles/collisions), favori, téléchargement,
corbeille récursive. Sélection multiple, restauration (racine si parent absent ou
supprimé, suffixe en cas de conflit) et purge confirmée dans la mémoire démo.

Fenêtres aperçu texte/image SVG locale, partage lecture seule avec durée fictive
et révocation. Aucune URL publique créée, aucun mot de passe saisi. Durée affichée
uniquement pour le scénario UI, pas d'expiration serveur. Fenêtres fermables avec
Échap, focus initial et boucle Tab ; pas de test navigateur/accessibilité physique
prétendu. Ajouter un exemple génère une progression de transfert synthétique,
pas de lecture du disque utilisateur. La fermeture des transferts masque la liste,
elle n'annule pas un transfert réel (il n'y en a pas).

L'état Fichiers reste en mémoire lors du changement de rubrique ; recharger le
site réinitialise tout. Aucun fetch/API ni nouvelle dépendance ajoutée.

### Déploiement de la refonte Drive

Commit `c31f786458ffacc5c27ac80156e201271c036d2c`, déploiement
`dpl_JCw7WYVp2nSPYSDQDoP1FpjkNJZc` **READY/PROMOTED**, même alias
https://phonenas-mock-demo.vercel.app. Remplace la livraison149b974 ci-dessus
qui reste historique.73tests frontend verts et builds validés ; récupération
publique confirme les nouvelles chaînes de l'explorateur. Cliquer **Fichiers**
pour ouvrir le module ; données toujours synthétiques.
