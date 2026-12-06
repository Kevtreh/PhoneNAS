> Finition courante : [CLOTURE_IMPLEMENTATION_MOCK.md](CLOTURE_IMPLEMENTATION_MOCK.md).
> Les implémentations mock transverses sont réalisées ; les réserves de rendu et
> de réel restent distinctes. Ce document conserve les preuves de l’étape antérieure.

# Lots restants — état consolidé et recette mock

Date de référence : 2026-11-30. SUIVI_PROJET.md conserve statuts et preuves.
Le cahier réel n'est pas terminé. Les réserves de cette page ne suppriment aucune
exigence Must. Ce bilan remplace la lecture des anciennes listes de manques mock
comme si elles étaient encore toutes actuelles ; leur historique est conservé.

## Livré côté simulation logicielle

| Lot | Réalisation | Preuves principales |
|---|---|---|
| 2 | Lecture chargement/échec/retry/annulation dans Monitoring, Services, Fichiers, Alertes, Sécurité, Maintenance et Hotspot. Paramètres garde ses erreurs import/format/lecture ; diagnostic garde copie impossible et téléchargement alternatif. Synthèse = données locales, pas une lecture distante. | LoadScenario.test, RemainingLots.test, Settings.test, DiagnosticPanel.test |
| 2 | Les enfants restent montés sous hidden en cas d'erreur : pas de perte du catalogue, règles, essais de réparation ou sélection. Exports et actions masqués pendant la lecture simulée. Timer retry 600ms, aucun fetch, aucune relance automatique. | Cas incident conservé après erreur et timer600ms explicitement nettoyé |
| 2 | Axe WCAG2A/AA **structure/noms seulement** sur9rubriques × FR/EN × sombre/clair,2modales de règles ; tests existants trapTab/Échap/focus/navigation et permissions. | Accessibility.test :36passagesaxe +2modales,4paires de palette ≥4,5:1 ; pas de moteur de rendu |
| 3 | Édition et suppression confirmée des règles. L'ancien épisode est résolu, pas effacé ; identifiant conservé en édition, identifiants nouveaux monotones,10règles/50alertes. État vide explicite. | Rules.test, Engine.test, RemainingLots.test |
| 3 | Cooldown0–86400s ; hystérésis bornée par métrique ; silence [début,fin[ dans T0=0–604800s ; horloge manuelle entière non décroissante et durée soutenue déclarée. | Tests GE/LE, bornes,NaN,temps rétrograde,durée,pause,silence,cooldown |
| 3 | Actions fermées : journal ou sauvegarde mock. Un déclenchement par épisode ; pas de répétition dans la bande d'hystérésis. Sauvegarde revérifie permission et maintenance ; si refus, alerte conservée sans rattrapage automatique. | Scénario maintenance active : compteurs rapport restent3 et une seule alerte |
| 4 |24logs synthétiques, âge/taille prédéfinis ; rétention1–90j, dry-run nombre/Ko, purge confirmée et rapport. Aucun logOS lu/retiré. | Cas16logs/440Ko puis8restants, annulation et maintenance |
| 4 | Optimisation SQLite : prévisualisation1024pages,64récupérables/256Ko, confirmation et rapport960pages. Zéro écriture SQLite. Ancien bouton ouvre cette prévisualisation, pas une notification seule. | Confirmation et rapport vérifiés |
| 4 | Profil personnalisé : plafondCPU10–100%, intervalle fermé5/10/30/60s. Le plafond affecte la carte CPU synthèse et détails, l'intervalle le timer local des paramètres. Presets cohérents ; aucun gouverneur Android. | Validation101refusé, profil10%/30s visible dans synthèse/paramètres |
| 4 | Services : incidents transitoire/permanent, healthcheck et réparation avancés par clic, plafond3tentatives **par incident**, transitoire réparé au2e, permanent arrêté au3e. Rôle et maintenance gardés. | Test3tentatives et réinitialisation explicite d'un nouvel incident |
| 5 | Progression transfert suspendue/interrompue/reprise au pourcentage conservé ; ne recrée pas le fichier. Fenêtre bornée3transferts, timers nettoyés. | Cas25% suspendu,échec25%,reprise50%,un seul fichier |
| 5 | Un checkpoint mémoire du catalogue(≤200entrées) ; prévisualisation nombres, confirmation remplacement, annulation, restauration et abandon des transferts. Ni contenu, disque, ni chiffrement/restic exécuté. | Capture→ajout→annulation→restauration sans exemple ajouté |
| 5 | Aperçus audio/vidéo **schématiques** de10s : dessin vidéo, forme d'onde silencieuse, play/pause/seek/fin, texte FR/EN. Aucun codec, son, fichier personnel ou piste réseau. | Timer borné10s, traduction et cleanup ; ne vaut pas lecture de vrais médias |
| 6 |14métriques temporelles(quatrepériodes/48points), détailsA01–A10 incluant CPU/cœurs/fréquence,RAM/cache/swap,températures,batterie,volumes,réseau/latencefermée,processusfiltre/tri,uptime/load,score94détaillé. Swap/capteur/SD/SMART indisponibles explicitement, jamais zéro. | Monitoring.test itère chaque métrique/période ; RemainingLots filtre/latence |
| 6 | Cohérence de session : détails utilisent la carteCPU ; bouton de règle copie la valeur de synthèse CPU/température/disque ; rapport fige ces valeurs et les compteurs de services/alertes/backups/hotspot. | Scénario de cohérence36,4°C et PDF CPU30/temp36,4/disque66 |
| 6 | Courbes historiques restent un jeu indépendant. Moyennes7j des rapports restent calculées depuis ces séries. Ni historique de la carte animée, ni alerte automatique sur les séries, ni collecteSSE réelle. | Réserves maintenues dans COMPARAISON_VUES.md et textesUI |
| 6 | Historique8instantanés sélectionnables, révisions monotones même après sélection ancienne ; aperçu/PDF/JSON/e-mail utilisent le même objet figé sélectionné. |10refresh→8entrées ; sélection#4 puisrefresh#12 |
| 6 | Hotspot : tableau6intervalles10min de trafic synthétique, source indépendante des compteurs ; connecteur réel indiqué indisponible, scénario de lecture/retry sans routeur. | Tables et absencefetch vérifiées ; aucune requêteDNS/REST |
| 7 | Accès rapport depuis synthèse, même composant/état dans Réseau, focus vers rapports. Capacités/indisponible/non implémenté et réserves visibles dans un panneau global. | Navigation/focus+historique et panneau testés |
| 7 | Confirmations destructives utilisent Overlay : suppression règle,purge logs,restauration catalogue. Cancel/Échap libres après rétrogradation. Nouveaux articles fichiers/alertes/healthchecks nommés pour distinguer boutons répétés. | Axe modales,tests refus et annulation |

## Recette utilisateur courte

1. Alertes : modifier règle1, cooldown60/marge2/silence10–20 ; tester T0=10
   (silence),20(déclenchement),21(valeur dans marge),22(valeur normale),30(cooldown),
   80(nouvel épisode). Une horloge rétrograde est refusée. Modifier résout l'ancien
   épisode et remet le runtime de cette règle à zéro. Pause/suppression conservent
   les alertes résolues. Une résolution manuelle ne réarme pas la condition :
   repasser par une valeur normale avant le prochain épisode.
2. Services : panne permanente→3cycles→bouton inactif. Échec de lecture puis
   annulation : compteur inchangé. Réinitialiser ouvre délibérément un nouvel
   incident ; ce n'est pas un daemon de surveillance autonome.
3. Maintenance : prévisualiser/purger logs ; confirmer optimisation ; appliquer
   profil10%/30s ; vérifier synthèse et paramètres. Réactiver maintenance avant
   une confirmation bloque l'exécution. Rétention de cette maquette de logs est
   distincte du réglage de conservation des métriques des paramètres.
4. Fichiers : capturer catalogue ; ajouter exemple ; pause/échec/reprise ;
   restaurer checkpoint après confirmation. L'exemple existe dès ajout comme
   auparavant : la progression est illustrative, pas une écriture différée.
   Ouvrir aperçus fictifs et changer type/position, sans uploader de média réel.
5. Synthèse→rapports : actualiser après opérations puis sélectionner ancien
   instantané. PDF/JSON/e-mail gardent la sélection, compteurCPU compris.
   Distinguer valeurs courantes figées et tendances historiques fictives.

## Écarts et réserves encore ouverts — pas de faux « tout terminé »

- **Lots2/7 PARTIELS** pour revue visuelle responsive exhaustive, contrastes réellement
  rendus(composition/opacité/hover), lecteur d'écran et tous les états de chaque
  modale. Axe sous jsdom désactive color-contrast (pas de layout/canvas) ; les4paires
  de palette sont des fixtures, pas une mesure de toute l'interface. Pas de
  navigateur automatisé disponible/installé par ce changement.
- Les états de lecture sont un exercice local, pas une gestion de timeout d'un
  backend connecté. Les données sont gardées montées/masquées, pas protégées par
  une autorisation serveur. Aucun réseau ou dispositif réel testé.
- Le lecteur média est une maquette explicitement muette, pas un décodeur. Le
  checkpoint catalogue n'est pas une sauvegarde de contenu. Le replay/cooldown
  n'est pas une planification système. Ne pas réutiliser ces simulateurs comme
  implémentation de production.
- A11 réel/SSE, F07backend, E08,VPN/TLS/intégrations et matériel conservent les
  réserves de SUIVI. Les preuves backend antérieures ne sont pas des preuves de
  raccordement de la démo. E08 BLOQUÉ/non abandonné ; matériel REPORTÉ.

## Validation de cette livraison

171 tests /38 fichiers PASS (96,51s), dont27 nouveaux tests depuis144. Lint/TS strict,
Prettier, buildsnormal/démo, check:demo et npmaudit :0vulnérabilité.
JSdémo364,34kB/112,68gzip ; CSS21,27kB/4,97gzip ;9entrées statiquesPWA,
aucunAPI/contenuutilisateur enprécache. Nouvelle dépendance **dev seulement**
`axe-core` pour audit DOM local ; aucune dépendance runtime/backend ajoutée.
CI `47651261850` SUCCESS sur `e60d35f` ; Vercel
`dpl_BFPHVPoGbybqywPDQvHtDZa4tQEk` READY/PROMOTED en22,841s.
Alias public https://phonenas-mock-demo.vercel.app assigné. Extraction publique
`?demo=remaining-lots` confirme capacités,14métriques,détails et healthchecks,
mais inclut les zones hidden et n'est pas une preuve de rendu visuel.
Résultats mémorisés purge/capture/restauration se retraduisent sans rejouer l'action.
