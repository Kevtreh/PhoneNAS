# Phase 4 — sécurité, état d'implémentation et limites

Référence unique : SUIVI_PROJET.md ; cahier FR-F01–F10. Phase4 EN COURS,
phases5–6 À FAIRE. Aucun accord implicite réseau, VPN, routeur, service ou déploiement.

## FR-F08 — catalogue et révocation des sessions

Panneau « Mes sessions actives », accessible à tout compte connecté pour ses
**propres** sessions, même lorsqu'il est lecteur. GET /api/v1/auth/sessions :
100 sessions non révoquées et non expirées maximum, ID/expiration/session courante
seulement. Pas de refresh, hash ou bearer exposés. ID de session n'est pas un jeton
autorisant. Pas d'historique IP/UA inventé : ces métadonnées ne sont pas enregistrées
pour les anciennes sessions. Pas de gestion des sessions d'un autre compte, même
par un admin ; la désactivation du compte existante reste un mécanisme distinct.

DELETE /api/v1/auth/sessions/ID, confirmation UI avant action : propriété revérifiée
côté serveur, révocation et audit IP/résultat dans une transaction. Access et refresh
associés refusés aux nouvelles requêtes ; ne coupe pas immédiatement un flux déjà
ouvert. Révoquer la session courante nécessite reconnexion, le panneau le signale.
Déconnexion globale existante révoque toutes les sessions, y compris hors catalogue.
Un résultat réseau inconnu nécessite relecture, pas de retry automatique caché.

## FR-F02 — TOTP optionnel par politique locale

pyotp est **déjà** dépendance runtime ; aucun nouveau module natif ni service ajouté.
Politique `PHONENAS_TOTP_SECRETS` : JSON ID utilisateur→secret base32 32 caractères
(160 bits), maximum128 comptes. Secrets SecretStr/repr masqué, erreurs de settings
sans input brut. Valeur par défaut vide : ne pas présenter TOTP activé pour un compte
non configuré. Aucun secret d'enrôlement/QR dans une API, un journal, Git ou Linear.

Préparation **locale**, à exécuter uniquement par un opérateur autorisé dans un
répertoire privé0700 hors dépôt et hors NAS. Exemple de forme de commande (adapter
les chemins locaux ; ce document n'exécute rien) :

```
backend/.venv/bin/python scripts/prepare_totp.py --user-id 1 --output /CHEMIN_PRIVE/totp.json
```

Le script crée un fichier0600 exclusivement, ne l'affiche pas, ne modifie pas .env,
n'active aucune politique et ne remplace aucun fichier. Importer le secret dans
l'authenticator **en local** via moyen sûr contrôlé, jamais chat/capture publique ;
sécuriser aussi sa sauvegarde hors ligne. Configurer ensuite le JSON dans le .env
privé0600/service approuvé et redémarrer par procédure existante. Ne pas activer
avant de disposer du second facteur et d'un accès local de récupération testé.
Pas de provisioning GUI ni de synchronisation cloud des seeds à ce stade.

Login demande toujours le champ optionnel « Code TOTP (si configuré) » ; l'API
ne divulgue pas quels comptes l'exigent. Pour un compte configuré : mot de passe
Argon2id **et** TOTP6chiffres/SHA1/période30s, fenêtre±1, comparaison constante.
Un code accepté réserve atomiquement un compteur croissant en SQLite (migration
0019) avant création de session ; deux demandes concurrentes du même code n'en
créent qu'une. Rejeu interdit, même après logout/redémarrage. Un code futur accepté
peut obliger à attendre la fenêtre suivante ; maintenir l'heure correcte du système.
Échecs TOTP partagent le verrouillage IP/compte existant, réponse générique401,
validation de forme422 sans écho du code. Un succès ne blanchit pas les échecs IP.

Chaque session est liée à l'empreinte SHA-256 de la politique (pas du code). Activer,
remplacer **ou retirer** un seed invalide les anciennes sessions à la prochaine
requête/access/refresh/grant média, pas de déconnexion rétroactive d'un flux ouvert.
Aucun seed dans DB : seulement anti-rejeu et empreinte à forte entropie. Secret de
signature API stable en production comme avant ; aucun repli vers clé codée en dur.
Désactiver le compte pendant vérification du mot de passe est revérifié avant login.

Récupération : **pas de codes de secours ni de reset MFA à distance** à cette étape.
Un administrateur local autorisé peut corriger/retirer la politique par procédure
config privée, ce qui invalide les sessions ; perte des accès locaux reste bloquante.
Cela doit être planifié, pas utilisé comme porte dérobée Web. Un utilisateur ne
peut pas désactiver son MFA via API ; activation admin locale explicite, non imposée
silencieusement à tous les comptes. Une rotation de seed conserve l'anti-rejeu et
peut demander jusqu'à deux périodes d'attente. Pas de seed ni URI dans diagnostic.

## Travaux Phase4 encore ouverts (ne pas confondre avec matériel)

- FR-F07 : panneau Exposition complet et alertes d'écart (inventaire passif existant
  seulement partiel, pas preuve d'absence de ports Internet).
- FR-F09 : sauvegarde config+SQLite **chiffrée** et test restauration non implémentés ;
  les snapshots rsync locaux Phase3 ne satisfont pas cette exigence.
- Déploiement TLS/proxy réel et revue J5 à compléter ; durcissement logiciel et audit
  bloquant du présent lot détaillés plus bas.
- FR-F10 : guide VPN et recette ; configuration réelle WireGuard/Tailscale nécessite
  accord avant changement réseau, ne pas exposer le NAS sur Internet pour simplifier.
- Authenticator réel/provisioning utilisateur, horloge Android, VPN externe, absence
  de ports Internet et budget performance restent non prouvés sur téléphone.

Les tests PC/mock ne valent pas pentest ni certification cryptographique. La
clôture de la Phase3 avec réserve E08 n'autorise pas à sauter la Phase4.

## Durcissement HTTP et audit du présent lot

Middleware **ASGI pur**, sans mise en tampon des corps : nosniff, DENY,
no-referrer, Permissions-Policy restrictive et cache no-store par défaut, CSP API
default-src none/frame-ancestors none/base-uri none/form-action none. Les politiques
plus spécifiques existantes (preview sandbox, etc.) sont préservées. Tests succès,
401/404, séquence de chunks et CORS sans autorisation cross-origin. Ce n'est pas
une preuve d'en-têtes sur une réponse500 produite hors middleware par le serveur
ou le proxy ; vérifier aussi la couche de déploiement. Aucun CORS permissif ajouté.

HSTS15552000s uniquement si environnement production **et scope HTTPS effectif**,
pas en lisant un X-Forwarded-Proto fourni arbitrairement. Pas d'includeSubDomains
pour ne pas modifier la politique de domaines hors PhoneNAS. TLS/proxy de confiance
à configurer/valider explicitement, aucune redirection/règle réseau installée ici.
Swagger interactif désactivé au démarrage en production ; OpenAPI JSON reste
accessible. En développement seulement, la CSP du Swagger préexistant autorise ses
scripts/styles CDN et inline ; pas un modèle de CSP pour la production.

Exemple deploy/nginx/phonenas.conf renforcé pour frontend même origine/script self,
blob pour aperçu, styles inline nécessaires aux graphes React, pas script inline.
**Exemple non appliqué** : aucun nginx/hotspot/certificat/port changé. Les réponses
API peuvent porter les deux CSP (intersection restrictive) ; pas de garantie de
rendu Swagger via cet exemple nginx. Les schémas JSON restent l'alternative.

Audit local exécuté : npm audit, zéro vulnérabilité signalée. pip-audit service PyPI
avait détecté21 entrées d'avis (doublons compris) dans les **outils** pip23.0.1 et
setuptools66.1.1. Mise à jour de l'environnement de développement seulement vers
pip26.3/setuptools84.2.1 ; nouvel audit : **aucune vulnérabilité connue signalée**.
Pas de dissimulation/ignore d'avis ; cela ne prouve pas absence de faille inconnue.
CI exige maintenant pip>=26.2/<27 et setuptools>=84.1/<85 dans ses environnements,
puis audit Python bloquant (plus de `|| true`/continue-on-error) et npm audit seuil
high bloquant. Les versions d'outils ne sont pas ajoutées au runtime Android ni
installées sur téléphone. Refaire audits sur dépendances/révision effectivement
déployées ; un résultat local à date ne prédit pas tous les futurs builds.

FR-F09 reste absent : une implémentation de chiffrement doit utiliser une primitive
éprouvée, pas un assemblage cryptographique maison. Une nouvelle dépendance native
ou un outil externe permanent nécessite le choix/accord utilisateur avant ajout.

Le TTL access est désormais validé entre1et15min en configuration (valeur invalide
refusée au démarrage, pas silencieusement tronquée). Une signature valide ne suffit
pas : les access tokens dont exp-iat dépasse900s sont refusés, y compris d'anciens
jetons trop longs émis avant ce durcissement. Les refresh restent révocables. Cela
peut exiger reconnexion si une ancienne installation utilisait une durée excessive.

### Mise à jour FR-F09

L'accord Restic a été obtenu après le présent état initial. L'implémentation locale
et sa procédure sont dans [SAUVEGARDE_CHIFFREE.md](SAUVEGARDE_CHIFFREE.md).
Les mentions précédentes « dépendance à choisir » sont historiques ; aucune
installation/activation téléphone ou réseau n'est autorisée par cet accord.
Validation réelle PC/CI à suivre dans SUIVI ; J5/VPN/Android restent non validés.
