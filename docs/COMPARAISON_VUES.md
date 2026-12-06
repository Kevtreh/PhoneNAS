# Vue d’ensemble et Monitoring — comparaison vérifiée

Lot2 logiciel mock, 2026-11-30. Pas de collecte réelle.

| Aspect | Vue d’ensemble | Monitoring |
|---|---|---|
| But | Synthèse rapide de session | Exploration détaillée d’échantillons |
| Cartes | CPU animé, mémoire/stockage/batterie fixes | Statistiques calculées sur la sélection |
| Courbe | 48 points fixes `useDemoState.graph`, illustration CPU | `sampleSeries` : 48 points déterministes par métrique/période |
| Temps | Indices sans horodatage ; timer anime seulement carte CPU | Offsets fictifs relatifs à T0 ; 1h/24h/7j/30j, pas une collecte historique |
| Navigation | Lien vers Monitoring | Retour vers synthèse ; sélection conservée entre rubriques |
| Interactions | Événements, synthèse santé, export illustration | Six métriques, zoom/décalage, lacunes, résumé, tableau et CSV sélection |
| Export | CSV de l’illustration CPU | CSV de la métrique/période/fenêtre sélectionnée |
| Erreurs | Pas de lecture distante | Scénario local chargement/échec/retry, distinct de capteur sans valeurs |

## Constat et décision

Les pages ne sont pas un doublon, mais les courbes n'ont **pas la même source**.
La dernière valeur de Monitoring n'est pas la valeur CPU courante et ne constitue
pas son historique. Changer période ne doit pas changer les cartes de synthèse.
Ces réserves sont maintenant visibles en FR/EN dans les deux pages. Le tableau
CPU natif déroulant donne accès aux mêmes 48 valeurs arrondies que son CSV.

Ne pas prétendre que cette clarification résout la cohérence dashboard–alertes–
rapports : cette harmonisation et les métriques du cahier restent au lot6.
La santé 94/100 et disponibilité sont fictives, sans calcul de santé de production.

## Accessibilité et états ajoutés

- Navigation de rubrique : focus vers titre h1 focalisable, sans autofocus initial
  ni déplacement au simple changement de langue. Échap du menu sans navigation
  conserve le retour au déclencheur ; trap/scroll existants testés.
- Texte secondaire slate500 éclairci en thème sombre, overrides clairs conservés ;
  summary tactile ≥44px. Ce correctif ciblé n'est pas une certification de contraste
  de tous les composants ni une validation lecteur d'écran physique.
- Monitoring : échec simulé annoncé, résultats/exports retirés pendant échec et
  chargement pour éviter de présenter un résultat périmé ; retry explicite 600ms,
  pas de boucle, annulation et cleanup timer au démontage/changement de scénario.
  Annuler rend le jeu fixe précédent (ne répare pas un connecteur réel).
- Aucun fetch, rôle lecteur autorisé (scénario de consultation), permissions métier
  inchangées. Les options de métrique/zoom restent éditables pendant une erreur.

## Preuves

144 tests /35 fichiers passent, dont3 nouveaux tests de scénario/focus/source.
Tests menu adaptés au contrat de navigation (titre après choix, déclencheur après
Échap). Lint, format, TypeScript, builds normal/démo, check:demo et audit0 verts.
Bundle démo JS321,40kB (99,14gzip), CSS21,19kB (4,95gzip).

Lot2 global **PARTIEL** : audit transversal des autres rubriques, confirmations,
contrastes complets, états d'erreur et recette navigateur encore à poursuivre.

Livraison : commit `ff0e83b`, CI `47643559599` SUCCESS ; Vercel
`dpl_9g7F3idp2L5h5aHV8NmHWCaFkc8T` READY/PROMOTED, alias public assigné.
Extraction publique `?demo=lot2` confirme les nouveaux textes et contrôles ; elle
inclut des zones hidden et ne remplace pas une recette visuelle/navigation réelle.

## Évolution lots restants

Monitoring possède désormais14métriques et des détails de sessionA01–10.
Les détailsCPU lisent la même carte animée que la synthèse ; les séries historiques
restent indépendantes comme annoncé. Une règle peut copier la valeur de synthèse
CPU/température/disque ; le rapport fige ces trois valeurs courantes en plus des
compteurs et de ses tendances7jfictives. Il ne lance pas l'évaluation automatique
d'une règle. Historique8rapports sélectionnables, lien synthèse→mêmeétatrapport.
Swap/SMART/SD/autrecapteur sont indisponibles, pas des métriques zéro.
