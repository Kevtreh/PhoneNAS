# Programme complet d’améliorations — demande « tout »

Date de référence : 2026-11-30. **Statut global : EN COURS.**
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
| 2 | États chargement/indisponible/échec/retry | PARTIEL | Inventorier parcours sans état d'erreur ; scénarios déterministes cohérents, retry annulable sans effet dupliqué ; import/PWA/capteur en couvrent déjà certains |
| 2 | Recette transversale | PARTIEL | Étendre la matrice rôles/langue/thème/maintenance/navigation aux confirmations, erreurs et exports ; tests existants ne sont pas une recette de tous les cas |
| 3 | Alertes : édition/suppression règles | À FAIRE | Validation et confirmation, épisodes associés traités sans perdre trace |
| 3 | Alertes : cooldown/hystérésis/plages de silence | À FAIRE | Horloge/scénario fictif explicite, limites et tests ; dédoublonnage seul ne suffit pas |
| 3 | Alertes : condition → action | À FAIRE | Actions fermées, permissions+maintenance respectées, historique borné, pas de commande réelle |
| 4 | Maintenance : rétention/purge de logs configurable | À FAIRE | Inventaire synthétique, dry-run/confirmation et rapport ; préférence rétention seule insuffisante |
| 4 | Maintenance : optimisation détaillée | PARTIEL | Remplacer notification simple par prévisualisation/résultat synthétiques, sans VACUUM réel |
| 4 | Maintenance : profils personnalisables | À FAIRE | Validation des paramètres et effets mock cohérents ; presets actuels ne suffisent pas |
| 4 | Services : panne/healthchecks/auto-réparation | À FAIRE | Scénarios bornés, plafond de tentatives anti-boucle, pas de vrai sv/réseau |
| 5 | Fichiers : transferts interrompus/reprise | PARTIEL | Scénarios pause/échec/retry/reprise déterministes et bornés ; progression actuelle seule insuffisante |
| 5 | Fichiers : sauvegarde/restauration et audio/vidéo fictifs | PARTIEL | Parcours détaillé de restauration et aperçu borné, sans envoyer/ouvrir de fichier personnel ni nouveau protocole réel |
| 6 | Monitoring : métriques manquantes/cohérence intermodules | PARTIEL | Reprendre matriceA01–12 et réconcilier les données synthétiques utiles ; six métriques actuelles pas exhaustives |
| 6 | Rapports : historique d'instantanés et distinctions | PARTIEL | Historique borné sélectionnable/exportable ; compteur de session et tendance fictive déjà distingués |
| 6 | Hotspot : statistiques temporelles et timeout | À FAIRE | Séries synthétiques et connecteur absent/timeout/retry sans requête au routeur |
| 7 | Revue visuelle thèmes/tableaux/graphes/modales | PARTIEL | Contrôles logiciels + retours visuels, pas de validation physique obligatoire inventée |
| 7 | Accès aux rapports hors Réseau | À FAIRE | Navigation cohérente sans dupliquer l'état des rapports |
| 7 | Confirmations/erreurs/états vides uniformes | PARTIEL | Inventaire des exceptions et composants/annonces cohérents, annulation toujours accessible |
| 7 | Capacités simulées/indisponibles/non implémentées visibles | PARTIEL | Diagnostic/bannières existent, reste un récapitulatif consolidé dans l'interface |
| 7 | Audit consolidé courant | PARTIEL | Synthèse de l'état courant avec références de preuves et historique conservé |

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
