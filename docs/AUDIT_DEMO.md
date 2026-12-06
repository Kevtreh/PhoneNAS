> Finition courante : [CLOTURE_IMPLEMENTATION_MOCK.md](CLOTURE_IMPLEMENTATION_MOCK.md).
> Les implémentations mock transverses sont réalisées ; les réserves de rendu et
> de réel restent distinctes. Ce document conserve les preuves de l’étape antérieure.

> **État courant :** voir [RECETTE_LOTS_RESTANTS.md](RECETTE_LOTS_RESTANTS.md)
> pour la couverture des lots2–7 et leurs réserves. Les listes datées ci-dessous
> sont un historique : elles ne doivent pas être lues comme l'état actuel entier.
> Revue visuelle/contrastes rendus toujours PARTIELLE ; cahier réel non terminé.

# Audit des manques — démo PhoneNAS

Date : 2026-11-30. Références : cahier sections7 et8, SUIVI_PROJET.md,
lecture des pages `frontend/src/preview` et inventaire `backend/app`.
Cet audit de code n'est ni une recette visuelle exhaustive ni une validation de
sécurité de production. SUIVI reste la référence des statuts du projet.

## Conclusion

La démo couvre les huit rubriques principales, mais **ne termine pas le cahier**.
Plusieurs boutons ne font qu'afficher une notification. L'application backend
existe séparément : une fonction absente du mock ne signifie pas backend absent.
Inversement, une animation mock n'est pas une preuve d'intégration réelle.

## Améliorations de ce lot

- Diagnostic dans Maintenance : JSON à champs fixes, copie locale avec secours
  texte/téléchargement ; pas d'URL/IP/UA/identifiant ni contenu saisi exportés.
  Versions des dépendances réelles explicitement inconnues (H04 PARTIEL mock).
- Lien clavier « Aller au contenu » avec cible focalisable.
- Historique d'alertes limité aux50dernières pour éviter une croissance sans borne.

## Manques mock constatés et priorités

| Priorité | Référence | Constat vérifié | Suite proposée |
|---|---|---|---|
| P1 | C08 | Le bouton maintenance change un booléen, sans bannière globale ni verrouillage cohérent des simulations lourdes | Ajouter bannière, garde centralisée et tests intermodules avant de prétendre le mode complet |
| P1 | C01/C02/C05 | Nettoyage et optimisation = notifications, pas d'inventaire sélectionnable, confirmation détaillée ou rapport | Dry-run structuré, sélection bornée, confirmation puis résultat synthétique ; rétention configurable |
| P1 | D01/D03/D04/D07 | Alertes : test/acquittement mais pas éditeur métrique/opérateur/seuil/durée, résolution, filtres ni scénarios anti-spam | Éditeur de règles borné et cycle de vie testable ; canaux toujours simulés |
| P1 | H01/H03 | Pas de page Paramètres dédiée, options dispersées ; pas d'import/export de configuration mock cohérente | Paramètres validés + import JSON versionné et borné sans secret ; thème clair à traiter explicitement |
| P2 | B01/B03/B05–08 | Services : état/action, logs réduits à un message ; pas PID/uptime, filtre de logs, ports ou réparation dans cette démo | Détail de service et logs synthétiques filtrables, puis ports/healthchecks |
| P2 | A01–12 | Dashboard synthétique et périodes ; Vue d'ensemble/Monitoring partagent le même rendu, pas d'exploration détaillée de tous les capteurs ni zoom complet | Différencier synthèse et monitoring, accessibilité des graphiques et détails capteurs |
| P2 | E02/E03/E04/E09–12 | Workspace mémoire ≠ transferts reprenables/Range/DAV/sauvegardes réels ; PDF local ne couvre pas audio/vidéo, USB ou intégrité réelle | Parcours transfert interrompu/restauration et rapport mock ; distinguer capacités backend existantes |
| P2 | F01–09 | Pas de connexion réelle dans la démo, rôles non exercés ; bascule2FA, révocation et snapshots synthétiques | Scénarios lecteur/opérateur/admin et refus explicites ; aucune garantie RBAC/crypto déduite du mock |
| P2 | H02 | Rapport hebdomadaire PDF fixe ; CSV hotspot reflète l'état courant mais pas le PDF | Rapport alimenté par un instantané des données mock avec période/limites explicites |
| P2 | G01–04 | Sessions/vouchers/abonnés interactifs ; pas de connecteur réel, import application existante ou statistiques temporelles hotspot | Conserver isolation ; ajouter scénarios timeout/indisponible et graphiques synthétiques |
| P2 | H04 | Diagnostic ajouté, mais pas de découverte réelle de versions/dépendances ni build SHA à l'écran | Métadonnées build publiques seulement ; découverte côté backend à vérifier séparément |
| P2 | §8.4 | Responsive/overlays testés logiciellement, mais contraste WCAGAA exhaustif, focus après navigation et lecteur d'écran non prouvés | Audit automatisé dédié et revue clavier ; ne pas déclarer WCAG conforme sans preuve |

P1/P2 = ordre proposé pour la **démo**, pas remplacement de MoSCoW ni autorisation
à abandonner un Must. Aucun changement de moteur DB, dépendance lourde ou réseau
proposé implicitement. Le thème clair requis reste absent ; ce n'est pas un report
matériel. La PWA ne garantit pas l'offline métier, seulement les ressources statiques.

## Ce qui ne doit pas être confondu avec les manques mock

- Backend existant : modules service_logs/service_ports/custom_checks, cleanup,
  managed_logs, scheduler, alert_rules/automations, NAS/DAV/backups, users et
  secure_backup présents. Leur présence seule ne prouve pas conformité : consulter
  les recettes et limites consignées dans SUIVI, pas cet inventaire.
- F07 Exposition backend : encore absent selon la réserve de phase4, le panneau
  Sécurité de la démo n'en est pas l'implémentation.
- E08 SFTP/SMB : BLOQUÉ/non implémenté, pas abandonné. VPN réel/J5, budgets et
  validations Android/USB restent non acquis, matériel REPORTÉ conformément à la
  demande. Aucune vérification physique effectuée ici.
- Restic autorisé comme outil externe optionnel, pas installé/activé sur téléphone
  par ce lot. Backend non modifié. Phases opérationnelles4–6 non clôturées.

## Ordre de travail recommandé (maximum5)

1. Fiabiliser mode maintenance global et parcours nettoyage/optimisation mock.
2. Compléter règles/filtrage/résolution d'alertes et cas d'erreur simulés.
3. Créer Paramètres cohérents (validation, import/export sûr, thème clair).
4. Détails services/logs/ports et distinction Monitoring/Vue d'ensemble.
5. Recette logicielle transversale des permissions simulées, accessibilité et rapports.

Ces travaux restent proposés, non déclarés réalisés. Ne pas ajouter de fournisseur
réel, service ou action routeur pour « compléter » une maquette sans accord distinct.

## Incident de dépendance découvert et corrigé pendant cet audit

CI47386959970 : frontend/audit réussis, backend en échec. Reproduction avec une
installation fraîche : FastAPI0.165.1 appelle `get_logger` avec des arguments
positionnels incompatibles avec opentelemetry-api1.46.0. Exception middleware
sur les requêtes, avant logique de login. Les annotations seules ne suffisaient
pas à conclure ; reproduction locale requise et effectuée.

Correctif : borne>=1.44,<1.46 sur **opentelemetry-api déjà transitive**, aucun SDK
ni exporteur ajouté, pas de désactivation des tests/auth. À lever après preuve
avec une version FastAPI compatible avec la nouvelle signature. Validation :
351tests backend réussis,2ignorés(fournisseurs externes absents),86,45%couverture,
Ruff/format/mypy verts. Audit Python sans vulnérabilité connue après mise à niveau
des outils pip/setuptools locaux comme dans la CI. Premier audit local détectait
les anciennes versions des outils de l'environnement, pas des paquets livrés.

Preuve finale correctif : commit8b79068, **CI47387799793 SUCCESS**. Frontend
d0c99f6 déployé **READY/PROMOTED** sur https://phonenas-mock-demo.vercel.app ;
page récupérée avec diagnostic et lien d'accès clavier servis.103tests frontend
locaux réussis/27fichiers ; contrôles lint/types/format/builds/checkPWA verts.

## Suivi du lot maintenance (après audit)

C08 : bannière globale + source maintenance unique et gardes désormais réalisées
pour actions services/backups/restauration/optimisation/tâches/nettoyage mock.
C01 : aperçu détaillé, sélection, confirmation et résultat en mémoire réalisés.
Les constats P1 du tableau restent historiques. Ce lot ne termine pas C08 réel
(sauvegarde avant redémarrage et garde universelle non prouvées), C02 rétention
configurable/purge automatique ni C05 rapport d'optimisation structuré. Actions
NAS/hotspot hors garde explicite ; aucun système réel protégé. Prochaine priorité
mock : règles/filtrage/résolution alertes puis Paramètres/thème clair/import-export.

## Suivi du lot alertes (après audit)

D01/D03/D07 renforcés **mock uniquement** : règles CPU/température/stockage à
seuil/opérateur/durée validés, sévérité, acquittement/résolution et filtres combinés.
Évaluation manuelle de scénarios, prévention doublon d'épisode non résolu et
résolution sur condition normale/pause. D04 reste PARTIEL : ni cooldown temporel
ni hystérésis ; D05/D06 non réalisés dans cette démo ; pas édition/suppression des
règles ni notification réelle. Les constats initiaux du tableau sont historiques,
non effacés. Prochaine priorité proposée : Paramètres/thème clair/import-export.

## Suivi du lot Paramètres (après audit)

H01/H03 et thèmeclair §8.4 réalisés **pour les préférences mock bornées** : page
dédiée, langue/thème/intervalle, rétention et canaux explicitement illustratifs ;
export/importJSONv1 local validé/limité4Kio et confirmé, reset préférences confirmé.
L'intervalle modifie le timer de simulation ; pas purge ou transport réel, pas
configuration complète du backend, pas restauration des données métier, pas de
persistance. Thème scoped couvre app+overlays mais audit de contraste/états visuels
exhaustif non réalisé. Constats initiaux conservés comme historique ; prochaine
priorité : détails services/logs/ports, Monitoring distinct puis rapports dynamiques.

## Suivi du lot services (après audit)

B01/B03/B06 renforcés **mock uniquement** : PID/durée illustratifs, modale
Détails/Logs/Ports, recherche+niveaux, journal borné/export filtré et association
ports/PIDfictifs. Restart crée une génération/PID nouveau et entrée de log,
stop retire le port du scénario. Pas de tail tempsréel, capteur/proc/commande,
healthcheck/auto-réparation, enregistrement de nouveau service ou scan réseau.
Durée statique et logs synthétiques explicites ; backend existant non modifié.
Prochaine priorité : distinguer Monitoring de Vue d'ensemble puis rapport dynamique.

## Suivi du lot Monitoring (après audit)

A12 renforcé **mock** : page Monitoring distincte, sixmétriques/quatrepériodes,
48points déterministes, zoom12/24/48 et déplacement, statistiques/tableau alternatif
et CSV même sélection. Données manquantes traitées sans zéro/interpolation.
Overview garde synthèse/illustrationCPU avec accès à l'exploration, anciens
sélecteurs de période décoratifs retirés. Pas de collecte réelle ni exhaustivité
A01–A12, synchronisation entre simulations ou conformitéWCAGAA revendiquées.
Prochain lot recommandé : rapport dynamique à partir d'un instantané de donnéesmock.

## Suivi du lot rapport dynamique (après audit)

H02 renforcé **mock** : rapportRéseaudynamique depuis agrégatscourants, instantané
figé/actualisationexplicite et détectionpérimé, même données aperçu/PDF/JSON/e-mail.
Tendances démosynthétiques7j, incidents nonhistoriques clairement distingués.
PDFDocumentsresteexemplefixe. Aucun planningmail/transport/collectehebdomadaire
réels ni donnéespersonnelles inclus. Constatsinitiaux conservés comme historique.
Prochaine priorité : recette transverse permissionssimulées/accessibilité/limites
et inventaire des mocks encore superficiels, sans nouveau fournisseur réel.

## Demande « tout » : état courant du programme

Voir [PLAN_AMELIORATIONS.md](PLAN_AMELIORATIONS.md) pour tous les lots acceptés et
non encore faits. **Programme EN COURS**, pas de clôture après la première livraison.
F03mock renforcé : rôles centraux lecteur/opérateur/admin, contrôles+gardes,
refus explicites et test de confirmation rétrogradée. Ce simulateur permet à
quiconque de changer de rôle ; aucun RBACserveur/données sensibles protégé.
Accessibilité complète, erreurs/retry et compléments métier avancés restent aux
statuts explicités dans le plan. Réel/F07/E08/matériel restent réserves séparées.
