# Vercel et Supabase — décisions local-first

## Évaluation de session (2026-11-30)

Les deux connecteurs ont été activés par l'utilisateur et interrogés en lecture
seule. Supabase : aucun projet accessible retourné. Vercel : aucun projet trouvé
par recherche « phonenas » (ce n'est pas une affirmation d'absence de tout projet
Vercel du compte). Aucune clé ni variable secrète lue/créée, aucun projet/domaine/
service/cloud payant créé, aucune DB migrée ou donnée privée transférée.

La liberté de décision sert ici à choisir une optimisation **compatible avec le
NAS local**, pas à ajouter une dépendance Internet. Le cahier ADR-02 impose SQLite
WAL par défaut, un budget mémoire/CPU Termux et un accès distant VPN. Remplacer
SQLite/Auth par Supabase sans besoin mesuré augmenterait la latence, la dépendance
réseau et le périmètre d'exposition. Le NAS continue à fonctionner sans ces clouds.

## Vercel : prévisualisation UI isolée, réalisée en code

But : revoir l'interface de fichiers depuis un artefact statique léger sans
publier le backend, la SQLite, les identités ou les fichiers du téléphone.

`cd frontend && npm ci && npm run build:preview` produit **dist-preview/** uniquement :
- entrée indépendante `preview.html` / `src/preview/main.tsx`, réutilisant NasPanel ;
- bannière permanente données fictives ; rôle lecteur synthétique, pas de login ;
- transport en mémoire à réponses fermées, ne conserve/n'appelle jamais fetch réseau
  original ; mutations refusées même en cas d'appel par code inattendu ;
- CSP `connect-src 'none'` comme deuxième barrière, scripts/CSS du même site seulement,
  aucune analytics/police distante ni SDK Supabase, aucune adresse d'API réelle ;
- module-preload polyfill désactivé dans ce build isolé ; téléchargement/aperçu de
  contenu fictif seulement ; pas de secret ou contenu privé dans le build ;
- configuration `frontend/vercel.preview.json` dédiée, headers nosniff/no-referrer/
  noindex/frame-ancestors none, pas de proxy/réécriture vers un NAS ;
- tests transport sans délégation réseau et build inclus dans validate.py et CI.

Cette prévisualisation n'est **pas déployée** à cette étape. Aucun lien Vercel n'est
inventé ; temps de réponse/CDN/coûts/protection d'un vrai déploiement non mesurés.
Pour l'activer ensuite, choisir explicitement le projet/équipe et sa protection
Preview, vérifier le plan/coût puis approuver la publication de ces seuls artefacts.
Utiliser root frontend et la configuration **vercel.preview.json**, ou déployer
uniquement le contenu dist-preview dans un projet dédié. Ne pas déployer le dépôt
entier avec une détection automatique susceptible de publier une autre entrée.
Ne pas utiliser `npm run build` pour cette démonstration cloud (c'est l'app réelle).

La config Vercel non standard n'est pas chargée automatiquement : la sélectionner
explicitement dans le déploiement approuvé. Elle ne crée pas de projet ni de domaine.
Les liens de partage réels restent servis par l'instance locale ; Vercel ne rend
pas un NAS privé accessible par magie et ne doit pas servir de tunnel public.

## Supabase : choix d'usage ultérieur, non implémenté/non activé

Usage pertinent à évaluer **après** la sauvegarde/intégrité locale FR-E09/E10 et le
chiffrement FR-F09 : destination hors site de sauvegardes chiffrées côté source.
Cela apporterait un second emplacement de récupération plutôt qu'une DB distante
obligatoire. Ce n'est ni un transfert déjà effectué, ni une preuve de restauration.

Conditions avant toute implémentation/activation distante :
1. Choix explicite du projet, région, budget et rétention ; pas de création facturable
   automatique, pas de contournement de plan/branching.
2. Chiffrement côté source, nommage opaque, archive et manifeste sans chemins
   privés en clair ; clé de déchiffrement hors Supabase et hors frontend ; test de
   restauration avec vérification d'intégrité et politique de révocation.
3. Bucket privé, politiques RLS/access minimaux testés ; aucune clé service-role
   dans Vite/Vercel/browser, aucune substitution du RBAC local ni double identité
   implicite. Ne pas exposer des tables utilisateurs/sessions/quotas du NAS.
4. Destination fixe côté serveur, opt-in séparé off, timeout/budget/bande passante/
   historique bornés, pas de retry automatique qui multiplierait coûts ou copies.
5. Définir qui peut exporter/supprimer et confirmer toute opération destructive.

Aucun SDK lourd, client Postgres distant, migration SQL Supabase ou nouveau daemon
n'est ajouté pour un besoin non validé. L'absence de projet existant n'empêche pas
l'implémentation locale Phase 3, qui reste prioritaire. Les fonctions absentes ne
sont pas présentées comme reports matériels. Le bénéfice Supabase reste **à évaluer**,
pas acquis par la seule connexion du compte.

## Écarts au cahier et retour arrière

Le build synthétique Vercel est un outil de revue optionnel ajouté à la demande de
l'utilisateur, pas un changement d'architecture de production ni une fonction NAS
Must de remplacement. Retirer l'artefact/config/commande preview n'affecte pas le
fonctionnement local. La dépendance DB SQLite, l'auth Argon2id/refresh révoquable et
le cloisonnement des fichiers demeurent inchangés. Pas d'exposition non-LAN ou de
modification DNS/firewall/hotspot/MikroTik, ni de fuite de fichiers de l'espace NAS.
