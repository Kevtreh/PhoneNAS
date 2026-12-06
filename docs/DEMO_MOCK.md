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

## Structure et adaptation mobile

```text
frontend/src/preview/
  Demo.tsx                     # assemblage/layout uniquement
  navigation.ts                # sections/types navigation
  hooks/useDemoState.ts        # état synthétique partagé entre pages
  pages/                       # Overview, Services, Files, Alerts,
                               # Security, Network, Maintenance
  components/Sidebar.tsx       # sidebar bureau + tiroir mobile
  components/Overlay.tsx       # dialogue/tiroir partagé, portal/focus/Escape
  files/
    FileWorkspace.tsx          # barre d'outils, emplacements, composition
    FileCard.tsx               # carte/ligne et actions
    FileDialog.tsx             # aperçu, partage, renommage, déplacement
    useFileWorkspace.ts        # état/actions du disque fictif
    data.ts                    # types et jeu de données synthétiques
    styles.ts                  # styles réutilisés des contrôles
```

Les pages restent montées pour préserver l'état fictif ; la page Fichiers est
masquée hors rubrique, sans nouvelle requête. Aucun chargement distant de pages
ni nouveau routeur ajouté. L'application connectée backend n'est pas réorganisée
par cette refonte de démonstration.

- Sous1024px : barre PhoneNAS fixe au défilement avec bouton Menu, tiroir latéral
  fermable par choix de page, croix, fond ou Échap ; sidebar bureau dès1024px.
- Emplacements Fichiers par sélecteur compact sur mobile ; navigation latérale
  et indicateur stockage détaillé sur grand écran. Recherche pleine largeur sur
  petit écran, filtres/actions repliables et noms longs tronqués.
- Actions fichiers et formulaires dans un portal, fenêtre basse sur mobile et
  centrée sur bureau : pas de menu coupé par overflow du panneau Fichiers.
- Contrôles tactiles minimum44px (zones de sélection incluses), champs16px sur
  petit écran pour éviter le zoom automatique iOS ; safe areas et hauteurs dvh.
- Overlay commun : focus initial, boucle Tab, fermeture Échap/fond, restauration
  du focus/défilement et arrière-plan application inert pendant ouverture.
- Styles supplémentaires limités aux classes démo/overlay, pas de changement
  global du comportement de l'application NAS connectée.

Preuves automatisées DOM : tiroir/navigation, focus/Tab/Échap, verrou de scroll,
sélecteur mobile, actions rendues hors conteneur et état préservé entre rubriques.
Ces tests jsdom ne mesurent pas le layout : aucun test physique Android/iOS,
screenshot navigateur ou certification d'accessibilité n'est prétendu. Recette
visuelle conseillée :320/375/390px, tablette768px et bureau1280px, portrait/paysage,
clavier virtuel, noms longs, dialogues et sélection multiple.

### Déploiement mobile et pages séparées

Commit `218d44c2a5266264dc47ae0cc6d2be1c2ce0d9ac`, déploiement
`dpl_FCwd7hCn4srXXDPyVXg8otyyff28` **READY/PROMOTED**, même alias public
https://phonenas-mock-demo.vercel.app. Remplace la refontec31f786, conservée dans
l'historique.78tests frontend verts, lint/types/format/deux builds verts. Récupération
publique confirme le nouveau texte Menu ; contrôle visuel mobile à faire par
l'utilisateur, pas prétendu automatisé. URL immuable protégée par Vercel ; utiliser
l'alias public sans contourner la protection du compte.

## Suite recommandée : langues, PDF et PWA (remplace les limites historiques correspondantes)

### FR/EN

Les libellés et les données synthétiques prédéfinies sont traduits : alertes,
historique/notifications déjà émis, noms des exemples, profils, unités/dates et
périodes. La langue HTML et le titre suivent le choix. Les noms saisis par
l'utilisateur restent inchangés ; les identifiants techniques/logs fournisseur ne
sont pas traduits. La langue revient au français au rechargement (pas de stockage
persistant ajouté). `npm run i18n:demo` régénère le catalogue des messages connus
pour traduire aussi les anciens événements en mémoire ; l'exécuter après ajout de
messages. Les données de démonstration ne sont pas des traductions de données NAS.

### PDF et e-mail

Dans **Réseau**, aperçu et téléchargement d'un vrai PDF d'une page, généré
localement à partir du rapport synthétique fixe. Dans **Fichiers → Documents**, un
exemple PDF supplémentaire est prévisualisable. Pas de parser de documents
utilisateur ni de lecteur Office, pas de CDN ni de dépendance PDF runtime.
Le générateur borné utilise Helvetica et texte ASCII (accents translittérés dans
le PDF). Il ne crée ni JavaScript, ni lien distant, ni formulaire PDF. L'aperçu
natif du navigateur peut être indisponible : le texte accessible et le téléchargement
restent proposés. Les Blob URLs sont libérées à la fermeture.

**Simuler un envoi e-mail** montre destinataire `demo@example.invalid`, pièce
jointe et confirmation. Aucun e-mail n'est envoyé, aucune adresse personnelle
n'est demandée. La confirmation est un événement de simulation, pas une preuve
de livraison. Le rapport reste fictif même si le téléchargement PDF est réel.

### PWA et hors-ligne limité

Le build démo génère `index.html`, manifeste standalone, icônes PNG192/512 et
`demo-sw.js`, par le plugin build `preview-pwa.ts`, sans bibliothèque/service
supplémentaire. Il n'est enregistré que par l'entrée démo en build production,
sur origine HTTPS compatible. **Ne jamais déployer ce worker sur l'origine d'une
application NAS réelle ni sur une origine partagée avec des services sensibles.**

Cache versionné par contenu, liste fermée de9ressources statiques (HTML démo,
JS/CSS hashés, manifeste/icônes). Pas de cache runtime ouvert : API, partages,
mutations, origines externes, URL avec query et PDF Blob ne sont pas interceptés.
Le précache refuse erreurs/redirections et HTML ne portant pas le titre PhoneNAS.
Le nettoyage ne supprime que les anciens caches `phonenas-demo-*` de cette démo.
Le stockage navigateur peut être évincé : ce n'est pas une sauvegarde de données.

Après un premier chargement en ligne et un précache réussi, les rubriques et
scénarios mock sont accessibles hors ligne via l'URL racine sans query. État
mémoire toujours remis à zéro au rechargement. L'indicateur attend l'activation
réelle du worker avant d'annoncer la disponibilité ; erreur/non-support indiqués.
L'installation n'est proposée que sur événement du navigateur, après clic ; aide
Safari/iOS fournie. La mise à jour attend une action explicite et prévient du
rechargement/perte de l'état mock. L'ancienne version peut rester visible jusqu'à
**Appliquer la mise à jour**. Pas de background sync, push ni collecte personnelle.

**Écart CSP explicite** : la CSP HTML de la démo autorise maintenant `connect-src`,
`worker-src`, `manifest-src` sur **self** pour les ressources PWA, images self/blob
et `object-src blob:` pour le PDF généré uniquement. Aucun hôte externe autorisé.
Cela remplace le précédent `connect-src none` ; les fonctionnalités métier mock
n'appellent toujours aucune API. Le modèle `vercel.preview.json` est mis à jour,
mais reste distinct des en-têtes HTTP du bootstrap Vercel actuel.

### Recette logicielle et limites de preuve

| Parcours | Preuve |
|---|---|
| Navigation/actions fichiers/services/alertes | Tests DOM existants conservés |
| Langue → alertes/historique/fichiers/lang HTML | Completion.test.tsx |
| PDF valide, offsets, limites, sans actions distantes | Tests générateur + lecture stricte pypdf locale |
| Aperçu PDF/alternative texte/nettoyage URL | Completion.test.tsx |
| E-mail uniquement simulé, aucun fetch | Completion.test.tsx |
| Install prompt uniquement après clic | Completion.test.tsx |
| Précache/refus API/origines/queries/erreurs/login | ServiceWorker.test.ts exécutant le worker dans une VM |
| Hors ligne sur cache atteint / mises à jour explicites | Même test VM ; pas preuve navigateur réel |
| Manifest/icônes/URLs de cache/CSP des fichiers émis | `npm run check:demo`, également bloquant CI |

Les tests VM/DOM ne prouvent pas une installation ou un rechargement hors ligne
réel sur Android/iOS. Ces vérifications physiques restent exclues comme demandé.
Un test visuel éventuel suit la matrice320/375/390/768/1280px ci-dessus ; aucun
résultat physique inventé. La prévisualisation native PDF dépend du navigateur.

Commandes : `npm run i18n:demo`, `npm run lint`, `npm run typecheck`,
`npm run format:check`, `npm test`, `npm run build`, `npm run build:preview`,
`npm run check:demo`, `npm audit --audit-level=high`.

Retrait PWA si retour arrière vers une version sans worker : dans les outils du
navigateur, désinscrire **uniquement** `demo-sw.js` et effacer les caches
`phonenas-demo-*` de l'origine démo. Ne pas effacer les données d'autres sites.
Un simple rollback serveur ne désinscrit pas automatiquement un worker déjà installé.

### Déploiement de la suite recommandée

Commit applicatif `5c3e6ff201b70f17e4374941b30b36c5ac810958`, déploiement
`dpl_AAztSrTwSpnG1jvNXqYh1c1JAQX5` **READY/PROMOTED**, build19,831s, même alias
https://phonenas-mock-demo.vercel.app. Le bootstrap exécute maintenant aussi
`npm run check:demo` ; index.html est généré par le plugin, plus de copie manuelle.
Page/manifeste/service-worker récupérés publiquement : nouveau filtre PDF, boutons
installation/mise à jour et manifeste PNG/standalone servis. Ce contrôle HTTP ne
prouve pas un cycle hors-ligne ou une installation physique.

CI code **47370467626 SUCCESS** : backend/frontend/audit bloquants verts, incluant
check:demo.89tests frontend locaux verts, parsing strict du PDF vert ; pas de
nombre distant de tests inventé. Les mentions antérieures sans PDF/PWA/FR-EN
complet restent historiques et sont remplacées pour le périmètre de cette démo.

## Réseau/hotspot : parcours interactifs supplémentaires

Le panneau Réseau reste désormais monté entre rubriques pour préserver son état
de simulation, et utilise `network/useHotspot.ts` + `HotspotPanel.tsx`.

- Onglets Sessions/Vouchers/Abonnés, navigation clavier flèches/Home/End,
  recherche et filtres actifs/inactifs, état vide explicite, disposition mobile.
-8sessions et3abonnés synthétiques initiaux ; IP de documentation192.0.2.0/24.
  Déconnexion confirmée ou annulable ; compteurs actifs mis à jour en mémoire.
- Création de vouchers fictifs : durée illustrative1h/24h/7j et profil1/5/10Mb/s
  en listes fermées ; codes déterministes `DEMO-0001…`, **pas des credentials**.
  Révocation confirmée et état désactivé. Limite20vouchers ; aucune expiration
  automatique, consommation de voucher ni authentification routeur simulée.
- Abonnés : alias synthétique unique `demo-` +2–20lettres/chiffres/tirets ; pas de
  champ e-mail ni de nom personnel demandé, maximum20. Désactivation confirmée
  déconnecte aussi leurs sessions mock ; réactivation ne reconnecte pas les clients.
- Export CSV local des sessions (noms/alias déterminés ou validés avec préfixe
  synthétique, pas de valeurs arbitraires commençant par une formule tableur).
- Rapports PDF du lot précédent : explicitement signalés comme **exemples fixes**,
  pas un rapport en direct des changements du bac à sable. CSV = état courant.

Les durées, débits, trafic et12clientsDHCP sont des exemples, jamais des mesures
réseau. Les modifications restent en mémoire et le rechargement les réinitialise.
Aucune requête MikroTik, création de compte réel, changement DNS/NAT/hotspot,
notification distante ou nouveau fournisseur backend. Aucune nouvelle dépendance.
Tests : création/révocation vouchers, confirmations/annulation, filtres/recherche,
validation alias, cascade désactivation sessions, clavier onglets, borne20vouchers
et préservation état entre rubriques. Pas de recette du routeur physique déduite.

### Déploiement hotspot interactif

Code `eaaf57c11dc5bbbc6c56bfe632fa77e5b08791b9`, Vercel
`dpl_6gV3q9pmCFXoudsBaeHJZUWSYmES` **READY/PROMOTED**, build19,620s,
https://phonenas-mock-demo.vercel.app.95tests frontend locaux réussis ; page servie
avec un query de recette pour éviter le cache de navigation, nouveau panneau
Hotspot/sessions/compteurs synthétiques vérifié. L'URL racine reste recommandée
pour le hors-ligne ; appliquer la mise à jour PWA si elle est proposée. Pas de test
routeur ni de nouvelle preuve physique. CI47372770917 encore en cours au contrôle
initial de livraison (audit réussi, frontend/backend en cours) : ne pas en déduire
une CI globale verte.

## Planification de maintenance simulée

Maintenance dispose d'un planificateur en mémoire : tâches quotidiennes de type
sauvegarde/nettoyage/optimisation (liste fermée), heure HH:mm valide,10tâches maximum,
pas de doublon type/horaire. Ajout, pause/reprise, retrait confirmé et exécution
manuelle confirmée ; annuler ne change rien. La pause empêche la simulation.
Historique borné aux10dernières réussites **synthétiques**. Les horaires sont
illustratifs, heure locale du navigateur, sans moteur de déclenchement automatique.
Pas de sauvegarde, suppression, commande shell, accèsSQLite ou timer réel ; état
conservé entre rubriques, réinitialisé au rechargement, libellés FR/EN.
Les boutons historiques de nettoyage/optimisation restent des aperçus/notifications
mock distincts. Aucune conformité à un ordonnanceur backend opérationnel déduite.
Recette : Maintenance → Planifier une tâche → choisir type/heure sans doublon,
ajouter ; pause/reprise ; Simuler maintenant → Annuler puis confirmer ; vérifier
historique ; retirer avec confirmation ; naviguer ailleurs/revenir, changer langue.

Livraison planification :196a94b, Vercel
`dpl_A87XpvhDCJmaXH91vrhYrjwbA5ry` **READY/PROMOTED**19,700s,
https://phonenas-mock-demo.vercel.app. Page publique récupérée et nouveaux libellés
confirmés ;99tests frontend locaux réussis et **CI47385071463 SUCCESS**. Aucun
rendu physique ou déclenchement réel revendiqué. Appliquer updatePWA si proposée.

## Audit et diagnostic local

Voir [AUDIT_DEMO.md](AUDIT_DEMO.md) pour les manques et priorités, sans confusion
avec le backend existant. Maintenance contient désormais un diagnostic JSON à
champs fixes : copie locale, secours texte et téléchargement en cas de refus du
presse-papiers. Ne collecte aucune URL/IP/UA, aucun fichier/identifiant/texte saisi ;
aucune requête réseau. Dépendances du téléphone explicitement non sondées. Ajout
d'un lien clavier Aller au contenu et limite50alertes mock en mémoire.

## Maintenance globale et nettoyage détaillé

La bannière maintenance est visible dans toutes les rubriques et permet de quitter
le mode. Source unique : model.maintenance. Garde runHeavy du modèle pour actions
services, snapshots et restauration/optimisation ; TaskPlanner et CleanupPanel
reçoivent le même état et revérifient la garde à la confirmation (y compris si
elle était déjà ouverte). Mode maintenance bloque les actions start/stop/restart,
sauvegarde/restauration, optimisation, simulation de tâche et nettoyage ; laisse
consulter, prévisualiser, exporter et configurer/retirer des tâches. Les actions
NAS purement mémoire et hotspot ne sont pas couvertes par cette garde : ce n'est
pas un verrou système réel ni un blocage universel des mutations.

Nettoyage : aperçu volontaire d'un inventaire fermé et prédéfini de44fichiers,
124Mo synthétiques répartis caches80Mo/24fichiers, temporaires28Mo/12fichiers,
logs16Mo/8fichiers. Sélection par catégories, volume/nombre sélectionnés, aucune
sélection par défaut. Confirmation détaillée et annulation sans effet ; après
confirmation, retrait uniquement des catégories choisies et résultat explicite,
sans changer l'espace disque réel affiché ailleurs. Impossible de retraiter une
catégorie supprimée en mémoire. Inventaire vide explicite ; rechargement reset.
Aucun parcours de répertoire, chemin utilisateur, suppression, upload ou commande.
Snapshot fictif borné20 pour éviter croissance infinie. Optimisation DB reste
notification simulée, pas un VACUUM ni une opération réelle.

Recette : Maintenance → Aperçu nettoyage → sélectionner → simuler → annuler puis
confirmer ; vérifier totaux/reste et persistance en changeant de rubrique. Activer
Maintenance : consulter/aperçu disponibles, actions lourdes listées désactivées,
bannière sur Services/Sécurité ; quitter la maintenance réactive les contrôles.
Tests logiciels incluent aussi le changement de garde sur confirmation ouverte,
inventaire vide et absence de requête fetch. Aucun essai physique requis ou déduit.

Livraison maintenance/nettoyage : e72bc87 ; Vercel
`dpl_HvSJKZ1nk5GnkkqDiqiC7feVTym1` **READY/PROMOTED**23,037s,
https://phonenas-mock-demo.vercel.app ; page publique récupérée avec nouveau
panneau de nettoyage. **CI47398455858 SUCCESS**,108tests frontend locaux réussis.
Appliquer la mise à jour PWA si proposée. Aucune validation physique déduite.

## Alertes : règles, filtres et épisodes simulés

Règles dans `preview/alerts` : maximum10, métriques CPU/stockage utilisé(0–100%)
ou température batterie(0–80°C), opérateurs≥/≤, seuil fini, durée entière0–3600s,
sévérité info/avertissement/critique. Aucun champ nom personnel. Ajout sans doublon
métrique/opérateur/seuil/durée ; pause/réactivation. Pas d'édition/suppression des
règles dans ce lot ; recharger réinitialise les exemples.

Bouton Tester le scénario : valeur et durée **déclarées** manuellement, aucune
mesure collectée ni temps réellement attendu. Si condition et durée atteintes :
création d'une alerte liée, sauf si un épisode non résolu existe déjà. Durée trop
courte : rien créé ; retour à condition normale : résolution de l'épisode lié.
Pause règle résout son épisode. Acquitter ne résout pas et ne permet pas de créer
un doublon. Résoudre manuellement ferme l'épisode et permet un nouvel épisode
au prochain test. Pas de cooldown temporel, hystérésis, DND ou automatisation
réelle ; D04 reste PARTIEL mock, aucune notification réelle pour D02.

Centre : identifiants stables, filtres texte/état/sévérité combinables, compteur
filtré/total, état vide, acquittement et résolution avec trace conservée tant
qu'elle n'est pas évincée par la limite50. Nouveaux tests/alertes et historique
précédent partagent cette borne ; aucune persistance serveur, accèsAPI ou canal.
La limite50 peut évincer un ancien épisode ; un nouveau test pourra alors en créer
un autre. L'état des règles/filtres/épisodes reste en mémoire entre rubriques.
FR/EN pour libellés/messages ; identifiants techniques métriques conservés dans
les détails d'événements. Module inchangé par le mode maintenance (évaluation
locale légère, sans action lourde ni notification).

Recette : Alertes → Ajouter une règle (valider bornes/doublon) → Tester la règle,
valeur≥seuil et durée insuffisante puis suffisante, rejouer (pas de doublon),
condition normale(résolution), relancer(nouvel épisode). Vérifier acquittement,
filtres/recherche/état vide, pause de règle et conservation en changeant rubrique.

Livraison règles/alertes :04ec409 ; Vercel
`dpl_3pbZLAWj8Z6TeaAEZzkwFJW7u52L` **READY/PROMOTED**20,315s,
https://phonenas-mock-demo.vercel.app ; page publique récupérée avec règles et
filtres/résolution. **CI47493649097 SUCCESS**,114tests frontend locaux réussis.
Appliquer mise à jourPWA si proposée ; aucun test physique/envoi réel déduit.

## Paramètres, thème et configuration locale

Nouvelle rubrique Paramètres (FR/EN) : thème sombre/clair, langue, intervalle du
graphe synthétique(5/10/30/60secondes), rétention illustrative(1/7/30jours) et
préférences canaux email/telegram/ntfy/sms, sans adresse ni credential. L'intervalle
agit vraiment sur le seul timer de simulation du graphe, avec nettoyage du timer
précédent. Rétention ne purge rien et canaux ne configurent aucun transport :
préférences exportables, tests d'alertes toujours fictifs indépendamment des choix.
Limite50alertes reste active. Profil énergétique précédent ne reconfigure pas ces
préférences automatiquement. État mémoire ; reload reset, pas localStorage.

Thème clair : paletteCSS scoped `.demo-app` et `.demo-overlay` via attribut
`data-demo-theme`, retiré au démontage. Navigation/drawers/modales portallées
couverts ; aucune règle activée sur l'application connectée. Pas de conformité
WCAGAA/exhaustivité visuelle physique revendiquée par les tests DOM ; contrastes
et apparences de tous les sous-états restent à recetter séparément. Manifest/
icônes PWA gardent leur palette statique ; pas de préférence système auto.

ExportJSONv1 contient exactement : version, theme, language, intervalSeconds,
retentionDays, channels. Pas de fichiers, alerts, historique, identifiants,
URL/chemin/secret. Import fichier local maximum4096octets, vérification taille
avant lecture puis tailleUTF8 du texte, JSONobjet non-tableau, clés exactes,
version1 et valeurs typées en listes fermées, canaux sans doublon. Invalide :
message générique sans réafficher contenu/nom du fichier, aucun effet. Valide :
apercuJSON fixe/annuler/confirmation avant application. Nouvelle lecture ou reset
invalide les réponses asynchrones périmées. Pas de requête réseau/import distant.
Réinitialiser demande confirmation et ne touche que ces préférences, langueFR
comprise, pas fichiers/tâches/alertes ; recharger réinitialise toute la démo.

Recette : Paramètres→Clair→ouvrir une modale ; changer langue/intervalle ; exporter,
importer le JSON exporté et annuler puis confirmer. Vérifier refus clé inconnue,
versionfuture/type incorrect ou >4Kio. Reset confirmé remet préférences par défaut.
Tests incluent schema/export, rejets, aperçu/cancel/apply, thème/overlay/nettoyage
attribut, changement timer et absencefetch. Aucun backend/provider réel ajouté.

Livraison Paramètres :3001915, Vercel
`dpl_djAXKtsP3XBYgxYamcb3wCm83eE1` **READY/PROMOTED**22,136s,
https://phonenas-mock-demo.vercel.app. Page publique récupérée avec nouvelles
préférences et export/import. **CI47518292240 SUCCESS**,120tests frontend locaux
réussis. Appliquer mise à jourPWA si proposée ; aucun essai physique déduit.

## Services : détails, logs et ports synthétiques

ServicesPage reste monté entre rubriques pour conserver générations et logs.
Liste fermée phonenas-api/nginx/rsync-backup, métadonnées dans services/data.ts.
Boutons Détails/Logs ouvrent une modale avec vues détails/logs/ports. PID et durées
initiales prédéfinis ; durée statique non chronométrée. Arrêt : PID/durée absents et
aucun port en écoute dans le scénario ; start/restart incrémente génération/PID et
remet durée0. Restart interdit à l'arrêt et toutes ces mutations restent bloquées
par runHeavy/maintenance. Pas sv/runit, shell, lecture/proc, healthcheck ou auto-repair.

Logs par service : messages fermés traduits FR/EN, séquence illustrative, filtre
niveauINFO/WARN/ERROR + recherche combinés, compteur/vide explicites, limite50
entrées(par éviction des plus anciennes). Actions start/stop/restart ajoutent
une entrée ; bouton erreur fictive ajoute un exempleERROR sans arrêter le service.
Aucun tail tempsréel ni timestamp système, aucune donnée personnelle. Export .log
local des seules entrées filtrées, BlobURL révoquée. Exports/messages ne contiennent
pas de valeur de recherche saisie. Lecture et ajout d'exemple léger autorisés en
maintenance ; pas un accès aux logs personnels du téléphone.

Ports : adresse de documentation192.0.2.20, TCP8000pour API/TCP443pournginx si
running ; rsync-backup est batch sans port même démarré. Association prédéfinie
et liée au PIDfictif courant, jamais un scan/lecture/proc ni preuve d'exposition.
Ces vues ne remplacent pas les endpoints backend service_logs/service_ports.
État et journaux remis à zéro au reload ; pas de dépendance/provider ajouté.

Recette : Services→Détails→Ports/Logs, filtrer niveau/texte et exporter ; ajouter
exemple erreur puis vérifier filtre et borne50 ; fermer, stop/start/restart et
vérifier PID/durée/ports/logs ; revenir après autre rubrique ; consulter pendant
maintenance (actions lourdes bloquées). Tests : listefermée/ports/absencefetch,
mutations cohérentes/persistance, filtres/vide/borne50, export+revocation, batch/EN.

Livraison services :1c1bfec, Vercel
`dpl_3ZLV3ycNgu7HqPjR9YiFM7bCupnt` **READY/PROMOTED**22,293s,
https://phonenas-mock-demo.vercel.app ; page publique récupérée avec PID/durées et
Détails/Logs. **CI47525635440 SUCCESS**,125tests frontend locaux réussis. Appliquer
updatePWA si proposée ; aucun test physique/OS réel déduit.

## Monitoring distinct de la synthèse

MonitoringPage est désormais séparé de OverviewPage et conserve sa sélection en
mémoire entre rubriques. Synthèse garde cartes/santé/activité et illustrationCPU
fixe, explicitement non collectée ; ses anciens boutons de période décoratifs
sont remplacés par un lien vers Monitoring. Le timer configurable anime uniquement
la carteCPU synthétique, pas un historique réel ni les séries Monitoring fixes.

Monitoring : CPU, mémoire utilisée, stockage utilisé, niveau batterie, température
batterie et débitdescendant.48points déterministes par métrique et période
1h/24h/7j/30j ; temps relatifs en secondes à un instantfictifT0, aucune date actuelle
ni mesure/capteur/API/provider. Fenêtre zoom48/24/12points, premier point au clavier
via slider borné, clamp lors d'agrandissement. Courbe/statistiques/tableau/CSV
utilisent exactement la sélection. Min/moyenne/max excluent les valeurs absentes.
Température contient des lacunes ; bouton scénario capteur indisponible rend tous
les pointsnull. Pas de substitution0, courbes scindées aux lacunes, points isolés
visibles. Si tout est absent, statistiques indisponibles et message dédié.

Tableau alternatif activable : en-têtes/légende/n°point/offsetT0/valeur(unité) ;
scroll clavier, maximum48lignes. CSV local de la sélection : mode=synthetic,
metric/period/offset_seconds/value/availability ; vide+unavailable aux lacunes,
pas de texte utilisateur/identifiant. Échelles graphiques fixes par métrique,
pas de vrai agrégat historique/zoomcontinu ou collecte à la volée. Les valeurs
Monitoring ne sont pas synchronisées aux cartes synthétiques/alertes/rapports.
FR/EN/clair-sombre, pas de conformitéWCAGAA physique exhaustive déduite des tests.

Recette : Overview→Explorer dans Monitoring ; choisir métrique/période, zoom12 et
déplacer premier point, comparer tableau/CSV ; agrandir zoom48(clamp) ; choisir
température puis scénario indisponible ; revenir après navigation/langue et
vérifier préservation. Tests : bornes/déterminisme/périodes, lacunes/stats/CSV,
absencefetch/distinction synthèse, zoom/clamp/tableau/persistance, indisponible/EN.

Livraison Monitoring :74fc181, Vercel
`dpl_9X8hvTSAHQEzrSgpPfKvxPqkLNL5` **READY/PROMOTED**19,956s,
https://phonenas-mock-demo.vercel.app ; page publique récupérée/exploration et
statistiques servies. **CI47536638121 SUCCESS**,130tests frontend locaux réussis.
Appliquer updatePWA si proposée ; aucune recettephysique/collecte réelle déduite.

## Rapport dynamique à instantané explicite

Le rapport Réseau ne repose plus sur le PDFfixe précédent. État hotspot remonté
au NetworkPage(useHotspot unique) et transmis à HotspotWorkspace+agrégats rapport ;
le composant HotspotPanel autonome reste disponible pour tests. Pas de copie de
l'état métier ni d'abonnement réseau. ReportsPanel capture au chargement un
instantané#1, détecte les changements des agrégats et propose Actualiser l'instantané
(#2,etc). Aperçu, PDFtéléchargé, JSON et récapitulatif d'e-mail restent sur le même
instantané jusqu'à actualisation volontaire, même si les compteurs source évoluent.
Langue peut changer la présentation sans modifier les valeurs. État mémoire/reset.

Agrégats capturés par listefermée numérique/boolean uniquement : services actifs/
total, alertes ouvertes/acquittées/résolues et critiques nonrésolues, snapshots
configuration fictifs, maintenance, sessionshotspot actives/total, abonnésactifs,
vouchersdisponibles et traficfictif total. Aucun nom/alias saisi, adresseIP, contenu
fichier, titre d'alerte, historiqueévénements, identifiantpersonnel ou secret.
Capture copie/fige les valeurs, bornées ; JSONexporté(version1, mode synthetic-only)
est distinct du fichier de préférencesJSON et n'est pas importable dans Paramètres.

Tendances CPUmoyenne/variationpremier-dernier en pointsde% et températurebatterie
moyenne : mêmes sériesdéterministes Monitoring7j/48points entières, tempsrelatifsT0,
sans dépendre du zoom/scénario capteur sélectionné dans Monitoring. Lacunes exclues
des moyennes, pas remplacées par0. Compteurs = session courante, **pas des incidents
hebdomadaires historiques** ; trafic total exemple, pas un débit réseau mesuré.
Le titre hebdomadaire est illustratif, aucun planning ou envoi automatique.

PdfPreview accepte les lignes/fichier du rapport fourni ; BlobURL révoquée à
fermeture/changement. PDFborné1page19lignes/24maximum120caractères, ASCIIHelvetica
avec translittération, sans liens/JS/champs. Documents garde son propre PDFexemple
**fixe**, non un instantané de l'app. E-mail uniquement destinataire
`demo@example.invalid`, même révision/compteurs affichés, sans saisie/transport.

Recette : Réseau→déconnecter session, vérifier avertissement rapportpérimé ; ouvrir
aperçu sans actualiser(données anciennes), actualiser puis aperçu/JSON/PDF/e-mail
(même révision/compteurs). Arrêter service, acquitter/résoudre alerte, créersnapshot
configuration puis revenir et actualiser. Tests : copiefermée/absencealiassecret,
FR/EN/PDFborné, gel/refresh/persistance, compteursintermodules, e-mail sansfetch.
PDFdynamique généré réellement puis relu strictement avec pypdf(1page, services1/3,
sessions7/8, instantané#2) ; aucune preuve de rendu natif physique déduite.
Outil pypdf local ignoré/non livré, aucune dépendance runtime nouvelle.

Livraison rapportdynamique :e2ed881, Vercel
`dpl_FiKCnnwZmUXf1zF1ZxxjNCw8ajbv` **READY/PROMOTED**23,272s,
https://phonenas-mock-demo.vercel.app ; pagepublique récupérée/instantané#1 et
commandesrapport servis. **CI47542613488 SUCCESS**,135tests frontend locaux réussis.
Appliquer updatePWA si proposée ; pas de renduPDFphysique ou collecte réelle déduit.

## Rôles simulés et programme complet « tout »

Programme global EN COURS : [PLAN_AMELIORATIONS.md](PLAN_AMELIORATIONS.md), sans
clôture implicite de tous les modules. Premier lot transversal : rôles mock,
matrice et contrôles `preview/access`. Défaut admin pour compatibilité de la démo ;
sélecteur visible permet à **tout visiteur** de devenir admin/opérateur/lecteur.
Ce n'est pas une connexion, une protection de données réelles, un jeton ni un RBAC
serveur. Backend existant non connecté/non modifié ; ses permissions restent
indépendantes. Ne jamais réutiliser ce mécanisme pour autoriser des requêtes réelles.

- Lecteur : consultation/navigation, previews, recherche/filtres/zoom, langue et
  thème, exports locaux/diagnostic et captures de rapport sans mutation métier.
- Opérateur : contrôles services, fichiers mock, réponse aux alertes et scénarios
  d'évaluation, exécution des tâches existantes/nettoyage/backups/maintenance,
  gestion hotspot. N'autorise pas de configurer règles/tâches/sécurité/préférences.
- Admin : ces actions + configuration règles/tâches/profils d'énergie/sécurité et
  import/reset/intervalles/rétention/canaux. Le rôle n'entre pas dans les JSON et
  ne s'importe pas. Language/theme restent des réglages de présentation pour tous.

`policy.ts` listefermée d'actions, unknown refuse ; PermissionButton désactive
les mutations interdites et revérifie le rôle au clic. Gardes additionnelles dans
helpers fichiers/hotspot, formulaires règles/tâches, scénarioalertes/runHeavy et
dispatchsétat métier(protectedState). Contexte rôlecourant lu à la validation,
ycompris ancienne référence et confirmation ouverte. Conditions de maintenance
restent cumulatives ; avoir le rôle admin ne les contourne pas. Les contrôles
annuler/fermer restent libres après rétrogradation. Les transferts mock déjà
lancés peuvent terminer leur animation ; aucun nouveau fichier créé par ce timer.

Le panneau Permissions offre matrice et test de refus **sans exécuter** ; refus
annoncé explicitement et traduit. Contrôle interdit possède indication technique
de permission dans title. D'autres contrôles de lecture/champ brouillon restent
accessibles sans valider une mutation. L'état mémoire est conservé entre rôles ;
changer de rôle ne réinitialise ni ne supprime les données mock. Reset reload
rétablit le rôleadmin ; pas de revendication RBAC réelsecurity. Hors provider, le
contexte par défautadmin sert les composants de démonstration autonomes/tests ;
la racine Demo complète est toujours sous AccessProvider.

Recette : rôlelecteur→services/logs/fichiers/alertes/hotspot/maintenance/paramètres,
lecture/exports et apparence permis, mutations désactivées ; opérateur→actions
métier autorisées mais config/règles/sécurité refusées ; admin rétablit contrôles.
Tests couvrent toutes actionspolicy, rubriques, refusFR/EN, rétrogradationmodale,
réactivationDOMartificielle bloquée et ancien dispatch refusé/helpers fichiers/
hotspot. Aucun secret/env/API/backend auth réel utilisé, aucune dépendance ajoutée.

## Lot2 — lecture, focus et distinction des vues

Voir [COMPARAISON_VUES.md](COMPARAISON_VUES.md) : synthèse de session versus
exploration d'un jeu fixe indépendant, liens aller/retour et sources explicites.
Monitoring expose un scénario local de lecture : échec, retry600ms annulable sans
réseau ; analyse/CSV masqués pendant attente/échec. Capteur indisponible reste
un scénario de lacunes distinct. Focus titre après navigation, retour déclencheur
pour Échap sans navigation ; tableau alternatif de l'illustration CPU ajouté.
Contraste texte secondaire sombre renforcé ; pas de revendication WCAG exhaustive.

## Lots2–7 : extensions transversales et métier

Voir [RECETTE_LOTS_RESTANTS.md](RECETTE_LOTS_RESTANTS.md) pour tous les scénarios,
limites et preuves courantes. Alertesédition/suppression/politiquesT0/actionsfermées,
servicespannes/réparation3cycles,maintenancepurge/optimisation/profilCPU+timer,
fichierstransfertreprise/checkpointcatalogue/médiaschématique,14métriquesetdétails,
cohérencesession+historiquerapports8captures,hotspot6intervalles,capacitésglobales.
Les états de lecture locaux n'effacent plus les enfants : règles/catalogue/essais
restent montés masqués pendant erreur/chargement. Aucun fournisseur réel appelé.
Axe-core est une dépendance de développement uniquement : audit noms/structure
sur36combinaisonsrubrique/langue/thème, pas de contrôle de contraste rendu jsdom.
**Programme EN COURS** pour réserves explicites de revue visuelle/accessibilité.

## Finition d’implémentation sans intégration réelle

[CLOTURE_IMPLEMENTATION_MOCK.md](CLOTURE_IMPLEMENTATION_MOCK.md) décrit confirmations
et états vides communs, pile des modales, récupération locale par rubrique et règles
responsive/mouvement réduit. Matrice84combinaisonslecture/retry et188testsverts.
Les règles/capacités métier restent des mocks explicites ; aucune connexion réelle.
Clôture de code du programme de démo distincte de la validation de rendu exhaustive
et du cahier de production, qui gardent leurs réserves dans SUIVI.
