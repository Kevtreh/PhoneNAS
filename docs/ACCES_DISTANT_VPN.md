# Accès distant PhoneNAS — VPN uniquement (FR-F10)

**Guide de préparation, pas attestation de connexion VPN réelle.** Aucun VPN,
compte, ACL, interface, DNS, NAT ou pare-feu créé/modifié par ce lot. Aucun port NAS
à publier sur Internet. Matériel/réseau/Android et compte VPN réels à valider avant
usage ; accord explicite requis avant toute installation/service/configuration.

## Choisir sans exposer le NAS

- Si un VPN WireGuard de confiance existe déjà : prévoir accès minimal au seul
  endpoint PhoneNAS via ce VPN et demander validation à son administrateur. Ne pas
  créer une redirection UDP/TCP sur MikroTik pour suivre ce guide. Sans VPN existant,
  cette option n'est pas « prête » et ne justifie pas une exposition Internet.
- Tailscale : évaluer les clients Android/PC et les ACL du compte autorisé, avec
  connexions sortantes et relais si nécessaire, **sans redirection entrante** ni
  publication publique du NAS. Aucun usage de Funnel, partage public ou route de
  sous-réseau globale par défaut. Vérifier offre/limites/confidentialité réelles avant
  activation ; aucun plan gratuit/payant garanti ni souscription par l'agent.
- Les paquets/applications VPN sont des services supplémentaires : ne pas installer
  ni activer sur le téléphone de production sans accord et procédure de retour arrière.
  Ne jamais partager private key WireGuard, clé d'auth Tailscale, QR ou token dans chat.

## Préconditions de déploiement privé

1. Recette locale PhoneNAS correcte et sauvegarde récupérable. Auth Argon2id/RBAC,
   TOTP configuré et testé localement pour les comptes autorisés, sessions révocables.
2. Backend non publié directement ; conserver proxy/interface de confiance existants.
   Ne pas déduire que les flux vers une IP VPN Android aboutissent au nginx local :
   vérifier expérimentalement les capacités VpnService, le routage et les permissions.
3. Accès ACL/VPN limité aux personnes/appareils nécessaires et au port applicatif
   existant. Pas de règle « tous vers tout », pas d'exit node/subnet router implicite.
4. TLS de confiance pour l'accès hors LAN conformément au cahier, nom/certificat
   correspondant ; ne pas contourner les erreurs certificat avec verify=false/-k.
   Choix du certificat et du DNS à approuver avant changement. Pas de TLS supposé
   simplement parce que le VPN chiffre le transport.
5. Proxy configuré pour ne faire confiance aux headers transférés que depuis ses
   adresses autorisées ; ne jamais laisser le client Internet choisir son IP d'audit.
   HSTS dépend du HTTPS effectif, pas d'un header arbitraire.

## Recette réelle à exécuter seulement sur l'installation approuvée

- Depuis le LAN autorisé, vérifier login/TOTP, lecture fichier de test non sensible,
  audit et révocation d'une session de test ; ne pas utiliser une donnée privée réelle.
- Depuis un autre réseau autorisé, VPN coupé : PhoneNAS doit être inaccessible, y
  compris HTTP/API/WebDAV/partage. Un timeout seul ne prouve pas l'absence universelle
  de ports publics ; contrôler aussi les règles existantes et les interfaces d'écoute.
- Activer le client VPN approuvé sans modifier les routes/hotspot existants ; vérifier
  HTTPS, certificat et identité du serveur, puis login/lecture/révocation. Code TOTP
  périmé/rejoué et lecteur en écriture doivent être refusés.
- Couper le VPN : nouvelles requêtes refusées ; un flux déjà ouvert peut ne pas être
  coupé instantanément. Tester explicitement et consigner le comportement, pas de
  garantie de coupure rétroactive par l'API.
- Vérifier que le hotspot et le panneau existants restent utilisables ; comparer les
  interfaces/routes/ACL/ports avant/après. Toute anomalie arrête la recette et déclenche
  le retour arrière approuvé, pas une modification réseau improvisée.

Conserver des preuves **expurgées** (date, état, résultat) dans SUIVI ; jamais clés,
IP privées inutiles, configuration complète de VPN ou captures de QR. Aucun résultat
réel n'est affirmé ici. Un mock ne doit pas être coché comme un VPN externe testé.

## Retour arrière

Désactiver uniquement le client/profil nouvellement autorisé selon procédure locale,
révoquer ses accès VPN et les sessions PhoneNAS associées. Ne pas purger une
configuration WireGuard/Tailscale/hotspot partagée ; toute suppression de règle ou
route nécessite validation de l'administrateur. Un guide n'autorise pas à toucher
au réseau pour « réussir » une case de recette.
