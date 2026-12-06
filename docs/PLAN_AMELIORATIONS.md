# Programme complet d’améliorations — demande « tout »

Date de référence : 2026-11-30. **Implémentation du programme mock : FAIT. Validation complète du rendu : PARTIEL.**
SUIVI_PROJET.md reste la référence des statuts/preuves ; ce document organise les
lots issus de la liste demandée, sans remplacer MoSCoW ni effacer l'historique.

## Règles de livraison

- Priorité à l'application **mock**, sans téléphone/routeur/cloud réels.
- Un lot risqué à la fois, recette puis documentation et déploiement de la démo.
- FAIT exige code, tests, contrôles, preuves et suivi. Un lot livré n'est pas la
  clôture du programme. Pas de WCAG/production/terrain prétendus sans preuve.
- Pas de nouveau service/réseau/dépendance lourde/changement DB/secret implicites.
- Les intégrations réelles ne sont pas autorisées par le seul mot « tout ».

## Liste exhaustive des améliorations acceptées

| Lot | Amélioration demandée | Statut actuel | Critère de sortie restant |
|---|---|---|---|
| 1 | Rôles lecteur/opérateur/admin simulés | FAIT (mock) | 141 tests ; CI47565111748 SUCCESS ; commit1d6b931 ; Vercel READY/PROMOTED (preuves dans SUIVI) |
| 2 | Accessibilité clavier/focus/noms/contrastes/annonces | PARTIEL | Audit logiciel dédié deux thèmes/dialogues/tableaux et corrections ; ne pas réclamer conformité exhaustive physique |
| 2 | États chargement/indisponible/échec/retry | FAIT (mock) | Scénario de lecture partagé et recette transverse testés, CI47651261850 SUCCESS ; limites dans RECETTE_LOTS_RESTANTS.md |
| 2 | Recette transversale | FAIT (mock, matrice finie) | Scénario de lecture partagé et recette transverse testés, CI47651261850 SUCCESS ; limites dans RECETTE_LOTS_RESTANTS.md |
| 3 | Alertes : édition/suppression règles | FAIT (mock) | 171 tests ; CI47651261850 SUCCESS ; Vercel READY. Voir RECETTE_LOTS_RESTANTS.md pour contenu et limites. |
| 3 | Alertes : cooldown/hystérésis/plages de silence | FAIT (mock) | 171 tests ; CI47651261850 SUCCESS ; Vercel READY. Voir RECETTE_LOTS_RESTANTS.md pour contenu et limites. |
| 3 | Alertes : condition → action | FAIT (mock) | 171 tests ; CI47651261850 SUCCESS ; Vercel READY. Voir RECETTE_LOTS_RESTANTS.md pour contenu et limites. |
| 4 | Maintenance : rétention/purge de logs configurable | FAIT (mock) | 171 tests ; CI47651261850 SUCCESS ; Vercel READY. Voir RECETTE_LOTS_RESTANTS.md pour contenu et limites. |
| 4 | Maintenance : optimisation détaillée | FAIT (mock) | 171 tests ; CI47651261850 SUCCESS ; Vercel READY. Voir RECETTE_LOTS_RESTANTS.md pour contenu et limites. |
| 4 | Maintenance : profils personnalisables | FAIT (mock) | 171 tests ; CI47651261850 SUCCESS ; Vercel READY. Voir RECETTE_LOTS_RESTANTS.md pour contenu et limites. |
| 4 | Services : panne/healthchecks/auto-réparation | FAIT (mock) | 171 tests ; CI47651261850 SUCCESS ; Vercel READY. Voir RECETTE_LOTS_RESTANTS.md pour contenu et limites. |
| 5 | Fichiers : transferts interrompus/reprise | FAIT (mock) | 171 tests ; CI47651261850 SUCCESS ; Vercel READY. Voir RECETTE_LOTS_RESTANTS.md pour contenu et limites. |
| 5 | Fichiers : sauvegarde/restauration et audio/vidéo fictifs | FAIT (mock) | 171 tests ; CI47651261850 SUCCESS ; Vercel READY. Voir RECETTE_LOTS_RESTANTS.md pour contenu et limites. |
| 6 | Monitoring : métriques manquantes/cohérence intermodules | FAIT (mock) | 171 tests ; CI47651261850 SUCCESS ; Vercel READY. Voir RECETTE_LOTS_RESTANTS.md pour contenu et limites. |
| 6 | Rapports : historique d'instantanés et distinctions | FAIT (mock) | 171 tests ; CI47651261850 SUCCESS ; Vercel READY. Voir RECETTE_LOTS_RESTANTS.md pour contenu et limites. |
| 6 | Hotspot : statistiques temporelles et timeout | FAIT (mock) | 171 tests ; CI47651261850 SUCCESS ; Vercel READY. Voir RECETTE_LOTS_RESTANTS.md pour contenu et limites. |
| 7 | Revue visuelle thèmes/tableaux/graphes/modales | PARTIEL | Contrôles logiciels + retours visuels, pas de validation physique obligatoire inventée |
| 7 | Accès aux rapports hors Réseau | FAIT (mock) | 171 tests ; CI47651261850 SUCCESS ; Vercel READY. Voir RECETTE_LOTS_RESTANTS.md pour contenu et limites. |
| 7 | Confirmations/erreurs/états vides uniformes | FAIT (mock) | 171 tests ; CI47651261850 SUCCESS ; Vercel READY. Voir RECETTE_LOTS_RESTANTS.md pour contenu et limites. |
| 7 | Capacités simulées/indisponibles/non implémentées visibles | FAIT (mock) | 171 tests ; CI47651261850 SUCCESS ; Vercel READY. Voir RECETTE_LOTS_RESTANTS.md pour contenu et limites. |
| 7 | Audit consolidé courant | FAIT (mock) | 171 tests ; CI47651261850 SUCCESS ; Vercel READY. Voir RECETTE_LOTS_RESTANTS.md pour contenu et limites. |

Les prochaines réponses poursuivent cet ordre sans redemander l'accord pour chaque
lot logiciel mock. Les tests logiciels sont maintenus ; pas de raccourci « tout
fait » ni de reclassification d'une fonction absente en report matériel.

## Réel : réserves séparées, pas mises en service par ce programme

| Élément | Statut/réserve conservée |
|---|---|
| Panneau Exposition backend F07 | À FAIRE selon SUIVI ; panneau mock ne le réalise pas |
| SFTP/SMB E08 | BLOQUÉ/non implémenté/non abandonné ; isolation et accord service/réseau requis |
| VPN/TLS/intégrations réelles | PARTIEL ; guides/logiciels ≠ déploiement ni validation de terrain |
| Android/USB/budgets/stabilité matériels | REPORTÉ, conformément à la demande ; pas acquis par tests DOM/CI |

Backend existant conserve son propre RBAC ; les nouveaux rôles frontend ne
l'exercent pas, ne le remplacent pas et n'en sont pas une preuve de sécurité.

### Avancement lot2 — première tranche livrée

Voir [COMPARAISON_VUES.md](COMPARAISON_VUES.md) : focus titre après navigation,
alternative tableau CPU synthèse, texte secondaire sombre, scénario de lecture
Monitoring (échec/chargement/retry/annulation). 144 tests ; CI47643559599 SUCCESS,
Vercel READY. Le lot2 reste PARTIEL (autres parcours et audit transversal ouverts).

### Poursuite de tous les lots — état consolidé

[RECETTE_LOTS_RESTANTS.md](RECETTE_LOTS_RESTANTS.md) décrit les implémentations,
critères couverts et réserves actuelles. Les anciens critères du tableau sont
conservés dans l'historique Git ; les descriptions ci-dessus pointent maintenant
vers les preuves courantes, pas vers une prétendue suppression de leur périmètre.
**Programme EN COURS**, lots2/7 visuels/accessibilité exhaustive restent PARTIELS.
Une maquetteaudio muette/checkpointcatalogue/réparation par cycles déclarés est
nommée comme telle et ne remplace pas le vrai moteur correspondant.

### Livraison confirmée

Code `e60d35f` (lot principal `f88f176`), CI `47651261850` SUCCESS,
Vercel `dpl_BFPHVPoGbybqywPDQvHtDZa4tQEk` READY/PROMOTED.
Tous les lots ont reçu leurs extensions fonctionnelles mock. Le programme ne
passe pas globalement FAIT : revue visuelle rendue/accessibilité exhaustive,
recette de tous les états et homogénéité complète restent PARTIELLES aux lots2/7.

### Demande de finition sans intégration réelle

Voir [CLOTURE_IMPLEMENTATION_MOCK.md](CLOTURE_IMPLEMENTATION_MOCK.md) : confirmations
et états vides communs, pile modales et focus, isolation des erreurs de rendu,
règles responsive et matrice84combinaisons. Le code des parcours mock est réalisé.
Les lignes PARTIEL de revue visuelle/accessibilité ne désignent plus du code métier
manquant dans ce programme : elles conservent les vérifications non démontrées.
Elles ne sont pas transformées en FAIT sur la seule base des tests DOM.

Livraison de finition : `706e12f`, CI `47652855343` SUCCESS ; Vercel
`dpl_2vnG6Ds6kgBumJveLpdHYmfmav12` READY/PROMOTED.188tests/40fichiers ;
matrice84combinaisons, aucunfetch. Les statuts PARTIEL de revue visuelle et
accessibilité exhaustive restent des réserves de validation, pas une clôture
implicite des exigences de production.
