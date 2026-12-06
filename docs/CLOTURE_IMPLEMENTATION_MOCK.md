# Clôture d’implémentation mock — sans intégration réelle

Date de référence : 2026-11-30. Demande : terminer les implémentations avant tout
raccordement réel. **Périmètre : le programme d’améliorations de la démo décrit dans
PLAN_AMELIORATIONS.md, pas la clôture du cahier de production.**

## Deux états distincts

- Implémentation des parcours mock des lots1–7 : FAIT (mock) ; livraison distante confirmée
  dans SUIVI. Les corrections transverses finales sont décrites ci-dessous.
- Validation visuelle rendue, accessibilité exhaustive et intégrations réelles :
  non acquises. Elles ne sont ni remplacées par jsdom ni reclassées en code réalisé.
  Les statuts PARTIEL/BLOQUÉ/REPORTÉ correspondants sont conservés dans SUIVI.

## Finition du code

### Confirmations et états vides

`ConfirmDialog` fournit résumé, Annuler, fermeture/Échap et validation protégée
via PermissionButton (rôle revérifié au clic, y compris DOM disabled contourné).
Utilisé pour suppression de règle, restauration de catalogue, purge des logs et
optimisation. Les gardes métier des appelants restent obligatoires : rôle, bornes,
maintenance, liste non vide. Les autres formulaires/dialogues existants conservent
Overlay et leurs gardes spécifiques ; la refonte n’affaiblit pas leurs validations.

`EmptyState` est partagé par fichiers, alertes/règles, hotspot, journaux des services,
tâches/historique, nettoyage et processus. Une absence de données reste neutre :
ni erreur réseau inventée, ni métrique indisponible convertie en zéro. Les scénarios
indisponibles du Monitoring gardent leur message distinct.

### Modales et clavier

Overlay gère une pile de panneaux. Seule la modale supérieure piège le focus et
répond à Échap ; retirer un parent avant son enfant ne libère pas prématurément
scroll/inert. Retour au déclencheur connecté sinon repli vers la modale restante
ou titre de page. Textarea, summary et tabindex sont pris en compte ; contrôles
désactivés, hidden/inert, détails fermés et éléments masqués par CSS sont exclus.
Les tests vérifient Tab/textarea, Échap imbriqué et démontage hors ordre LIFO.

### Erreurs inattendues

Chaque rubrique est isolée par `SectionBoundary`. Une erreur de rendu n’emporte
plus les autres rubriques ni le modèle partagé. Message FR/EN sans contenu de
l’exception, sans stack affichée ni télémétrie ajoutée. Réessayer remonte seulement
la rubrique concernée. **Son état local peut être perdu** : avertissement explicite.
Ce mécanisme n’est pas une reprise transactionnelle et ne capture pas les erreurs
asynchrones/événements ; leurs contrôles attendus restent dans les parcours dédiés.

### Responsive et préférences d’affichage

Contrôles/fieldset bornés à la largeur disponible, valeurs longues cassables,
textarea redimensionnable verticalement, curseur disabled explicite. Préférence
reduced-motion respecte les animations/transitions CSS ; mode forced-colors garde
un focus système visible. Pas de prétention à une inspection visuelle effective
sur tous les écrans : ce sont des règles implémentées, pas des captures validées.

## Recette logicielle

- Nouvelle matrice finie : **7 rubriques × 3 rôles × 2 langues × 2 thèmes = 84
  combinaisons**. Dans chacune : échec, retry, annulation, attente annulée puis
  nouvelle lecture réussie. Aucun fetch. Les mutations restent couvertes par les
  tests de permissions/maintenance/confirmations existants.
-5tests de contrats communs : focus/empilement, démontage, refus après changement
  de rôle, isolation/récupération d’erreur, rubrique inactive cachée.
- Suite complète : **188 tests /40 fichiers PASS**,155,74s. Après mutualisation des
  derniers états vides,34tests ciblés supplémentaires verts ; CI distante finale
  et déploiement à consigner dans SUIVI.
- ESLint, TypeScript strict, Prettier, builds normal/démo, check:demo et audit npm
  verts. Dernier bundle démo JS366,63kB/113,66gzip ; CSS21,74kB/5,09gzip.
- Aucun paquet, service permanent ou dépendance runtime ajouté à cette finition.

## Limites du périmètre conservées

Tout reste en mémoire : droits UI modifiables par le visiteur, compteurs et capteurs
fictifs, médias schématiques muets, checkpoint de catalogue sans sauvegarde des
contenus, réparation de services par cycles déclarés. Pas d’authentification réelle,
commande système, routeur, flux capteur, codec personnel ou messagerie connectés.

F07backend absent, E08 BLOQUÉ/non abandonné, VPN/TLS/intégrations PARTIELS et matériel
REPORTÉ conservent leur propre statut. La cohérence mock actuelle ne valide aucun
comportement de ces intégrations. Le cahier et les phases de production ne passent
pas FAIT parce que le périmètre d’implémentation de la démo est terminé.

Pour les fonctionnalités métier déjà livrées : RECETTE_LOTS_RESTANTS.md.
Pour les preuves de livraison courantes : SUIVI_PROJET.md.

## Livraison confirmée

Commit applicatif `706e12f` ; CI `47652855343` SUCCESS(frontend/backend/audit).
Vercel `dpl_2vnG6Ds6kgBumJveLpdHYmfmav12` READY/PROMOTED en23,787s,
alias https://phonenas-mock-demo.vercel.app assigné. Le déploiement confirme la
publication du build ; il ne prouve pas une conformité visuelle/WCAG exhaustive.
