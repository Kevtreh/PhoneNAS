# Cahier des charges — PhoneNAS

**Panneau web de supervision, d'optimisation et de stockage pour un téléphone Android transformé en mini-serveur**

| | |
|---|---|
| **Version** | 1.0 (document de présentation) |
| **Date** | 30 novembre 2026 |
| **Stack** | Backend Python (FastAPI) · Frontend React (TypeScript) |
| **Plateforme cible** | Google Pixel 2 XL sous Termux (Android) |
| **Statut** | Proposition à valider |

---

## Table des matières

1. [Résumé exécutif](#1-résumé-exécutif)
2. [Contexte et problématique](#2-contexte-et-problématique)
3. [Objectifs et indicateurs de réussite](#3-objectifs-et-indicateurs-de-réussite)
4. [Périmètre](#4-périmètre)
5. [Utilisateurs et cas d'usage](#5-utilisateurs-et-cas-dusage)
6. [Contraintes spécifiques au téléphone](#6-contraintes-spécifiques-au-téléphone)
7. [Exigences fonctionnelles](#7-exigences-fonctionnelles)
8. [Exigences non fonctionnelles](#8-exigences-non-fonctionnelles)
9. [Architecture technique](#9-architecture-technique)
10. [Stack technologique](#10-stack-technologique)
11. [Modèle de données](#11-modèle-de-données)
12. [Spécification de l'API](#12-spécification-de-lapi)
13. [Interface utilisateur (UX/UI)](#13-interface-utilisateur-uxui)
14. [Sécurité](#14-sécurité)
15. [Déploiement et exploitation](#15-déploiement-et-exploitation)
16. [Stratégie de tests](#16-stratégie-de-tests)
17. [Planning et feuille de route](#17-planning-et-feuille-de-route)
18. [Risques et mitigations](#18-risques-et-mitigations)
19. [Évolutions futures](#19-évolutions-futures)
20. [Annexes](#20-annexes)

---

## 1. Résumé exécutif

**PhoneNAS** est une application web qui transforme un smartphone Android, branché en permanence, en **mini-serveur domestique supervisé** : une sorte de NAS personnel doté d'un tableau de bord complet.

L'application répond à trois besoins :

1. **Voir** : surveiller en temps réel la santé du téléphone (CPU, RAM, température, batterie, stockage, réseau, services).
2. **Agir** : optimiser, nettoyer, redémarrer des services, changer de profil d'énergie, le tout depuis un navigateur.
3. **Stocker** : offrir des fonctions NAS (explorateur de fichiers, partages, sauvegardes) avec des garde-fous adaptés à la fragilité d'un appareil mobile.

Le projet s'appuie sur une base déjà opérationnelle : un Pixel 2 XL qui fait tourner, sous Termux, un serveur web, une base de données, une file de tâches, un planificateur et un moniteur, et qui pilote déjà un routeur MikroTik en mode hotspot. PhoneNAS généralise cette expérience en un produit réutilisable, sécurisé et documenté.

---

## 2. Contexte et problématique

### 2.1 Situation actuelle

- Un Pixel 2 XL héberge déjà une application de gestion hotspot (portail captif, vouchers, sessions, abonnés) servie sur `192.168.1.24:8081`.
- Les services (serveur web, PHP-FPM, base de données, queue, scheduler, monitor) sont gérés par `sv` (runit) sous Termux.
- Un routeur MikroTik hAP ac2 (RouterOS 7.12.1) est piloté par l'API REST.
- Un plan de test et de durcissement a déjà été mené (comptes dédiés, mots de passe root de base de données, audit d'exposition).

### 2.2 Problèmes constatés

| Problème | Conséquence |
|---|---|
| Aucune vue globale sur la santé du téléphone | Une surchauffe, une batterie gonflée ou un disque plein ne sont détectés qu'après la panne |
| Gestion des services en ligne de commande uniquement | Dépannage lent, nécessite un accès SSH ou ADB |
| Pas d'historique des métriques | Impossible d'analyser une dégradation dans le temps |
| Android tue les processus en arrière-plan | Services instables sans supervision active |
| Pas de fonction de stockage centralisée | Le téléphone reste sous-exploité alors qu'il est allumé 24h/24 |

### 2.3 Opportunité

Un smartphone de seconde main offre un petit processeur ARM, de la RAM, du stockage flash, une batterie intégrée (qui fait office d'onduleur) et une connectivité Wi-Fi. Pour un coût quasi nul, il constitue une plateforme de serveur léger, à condition de le superviser sérieusement.

---

## 3. Objectifs et indicateurs de réussite

### 3.1 Objectifs

| ID | Objectif |
|---|---|
| OBJ-1 | Offrir un tableau de bord temps réel de la santé du téléphone |
| OBJ-2 | Conserver un historique exploitable (24 h, 7 j, 30 j, 1 an agrégé) |
| OBJ-3 | Permettre des actions d'administration sûres (services, nettoyage, profils d'énergie) |
| OBJ-4 | Prévenir les pannes par des alertes et de l'auto-réparation |
| OBJ-5 | Fournir des fonctions NAS de base (fichiers, partage, sauvegarde) |
| OBJ-6 | Rester léger : l'outil de supervision ne doit pas être la cause de la surcharge |
| OBJ-7 | Être sécurisé par défaut (authentification, rôles, audit, accès distant chiffré) |

### 3.2 Indicateurs de réussite (KPI)

| KPI | Cible MVP | Cible V3 |
|---|---|---|
| Consommation RAM du backend | < 150 Mo | < 250 Mo |
| Consommation CPU moyenne au repos | < 5 % | < 8 % |
| Latence d'affichage du dashboard | < 1 s | < 1 s |
| Fraîcheur des métriques | ≤ 10 s | ≤ 5 s |
| Disponibilité de l'API (hors coupure électrique) | ≥ 99 % | ≥ 99,5 % |
| Délai de détection d'un service tombé | ≤ 30 s | ≤ 15 s |
| Alertes envoyées sans faux positif répété | ≥ 90 % | ≥ 95 % |
| Couverture de tests backend | ≥ 70 % | ≥ 80 % |

---

## 4. Périmètre

### 4.1 Inclus

- Collecte et visualisation de métriques système et Android.
- Gestion des services Termux (`sv`).
- Alertes multi-canaux et règles d'automatisation.
- Optimisation et maintenance planifiée.
- Explorateur de fichiers web, partage, sauvegardes.
- Authentification, rôles, audit, 2FA.
- Intégration optionnelle MikroTik / hotspot (module).
- PWA responsive, thème sombre.

### 4.2 Exclus (version 1)

- Gestion multi-appareils en parc (prévue en V4).
- Accès root ou modifications du système Android nécessitant le déverrouillage.
- Remplacement complet d'un NAS professionnel (RAID, haute disponibilité).
- Application Android native (la PWA suffit).
- Streaming multimédia avancé (transcodage).

### 4.3 Hypothèses

- Le téléphone est branché en permanence et connecté au Wi-Fi.
- Termux et Termux:API sont installés et autorisés.
- L'utilisateur a un accès administrateur au téléphone et au réseau local.
- Le téléphone n'est pas rooté (le root est un plus, jamais un prérequis).

---

## 5. Utilisateurs et cas d'usage

### 5.1 Profils

| Profil | Description | Droits |
|---|---|---|
| **Administrateur** | Propriétaire du téléphone, gère tout | Lecture, écriture, actions sensibles, gestion des utilisateurs |
| **Opérateur** | Personne de confiance chargée de l'exploitation | Lecture, actions courantes (redémarrer un service, nettoyage) |
| **Lecteur** | Consultation uniquement | Lecture des dashboards et des fichiers autorisés |
| **Invité de partage** | Accès par lien temporaire | Téléchargement d'un fichier ou dossier précis |

### 5.2 Cas d'usage principaux

| ID | Cas d'usage | Acteur |
|---|---|---|
| UC-01 | Consulter l'état global du téléphone en un coup d'œil | Tous |
| UC-02 | Recevoir une alerte quand la température dépasse 45 °C | Admin |
| UC-03 | Redémarrer un service en échec depuis le navigateur | Admin, Opérateur |
| UC-04 | Basculer en profil « Éco » pendant une coupure d'électricité | Admin |
| UC-05 | Parcourir et télécharger des fichiers stockés sur le téléphone | Admin, Lecteur |
| UC-06 | Partager un fichier via un lien expirant dans 24 h | Admin |
| UC-07 | Sauvegarder automatiquement un dossier vers le Pixel | Admin |
| UC-08 | Analyser l'évolution de la batterie sur 30 jours | Admin |
| UC-09 | Nettoyer caches et logs lorsque l'espace est faible | Admin, Opérateur |
| UC-10 | Voir les clients connectés au routeur MikroTik | Admin |
| UC-11 | Consulter le journal d'audit des actions sensibles | Admin |

---

## 6. Contraintes spécifiques au téléphone

| Contrainte | Détail | Réponse du projet |
|---|---|---|
| Arrêt des processus en arrière-plan | Android applique des politiques agressives d'économie d'énergie | `termux-wake-lock`, exclusion de l'optimisation de batterie, Termux:Boot, chien de garde interne |
| Accès limité à `/proc` | Les versions récentes d'Android restreignent certains fichiers | Lecture via `/sys`, Termux:API, et `dumpsys` quand c'est possible |
| Batterie en charge permanente | Risque de gonflement et de dégradation | Surveillance température/tension/santé, alertes, recommandation de limite de charge à 80 % |
| Ports inférieurs à 1024 | Non disponibles sans root | Utilisation de ports élevés (8081, 8443) |
| Usure du stockage flash | Écritures fréquentes = vieillissement | Agrégation en RAM, écriture groupée, rétention automatique, logs limités |
| Chaleur | Pas de ventilation active | Throttling logiciel : pause des tâches lourdes au-dessus d'un seuil |
| Ressources limitées | RAM et CPU modestes | Python asynchrone, pas de dépendances superflues, front compilé en statique |
| Compilation de paquets Python | Certaines bibliothèques natives sont lourdes à compiler sur Termux | Privilégier les paquets disponibles via `pkg`, vérifier chaque dépendance à l'avance, compiler le front ailleurs |

---

## 7. Exigences fonctionnelles

Priorité : **M** = Must (indispensable), **S** = Should (important), **C** = Could (souhaitable).

### 7.1 Module A — Monitoring système

| ID | Exigence | Prio |
|---|---|---|
| FR-A01 | Afficher l'utilisation CPU globale et par cœur, avec la fréquence courante | M |
| FR-A02 | Afficher RAM utilisée/libre/cache et swap éventuel | M |
| FR-A03 | Afficher les températures disponibles (CPU, batterie, autres capteurs thermiques) | M |
| FR-A04 | Afficher l'état de la batterie : niveau, état de charge, température, tension, courant, santé | M |
| FR-A05 | Afficher l'espace disque (stockage interne, carte, disque USB-OTG) avec pourcentage et espace libre | M |
| FR-A06 | Afficher le débit réseau entrant/sortant, la latence vers une cible configurable, la qualité du signal Wi-Fi | M |
| FR-A07 | Afficher la liste des processus avec CPU/RAM, triable et filtrable | S |
| FR-A08 | Afficher le temps de fonctionnement (uptime) et la charge moyenne | S |
| FR-A09 | Calculer et afficher un **score de santé** de 0 à 100 avec détail des composantes | S |
| FR-A10 | Afficher l'état d'un disque USB (SMART si disponible) | C |
| FR-A11 | Rafraîchissement en temps réel du dashboard via flux SSE/WebSocket | M |
| FR-A12 | Historique en graphiques (1 h, 24 h, 7 j, 30 j) avec zoom et export CSV | M |

### 7.2 Module B — Gestion des services

| ID | Exigence | Prio |
|---|---|---|
| FR-B01 | Lister les services `sv` avec état, PID, durée de fonctionnement | M |
| FR-B02 | Démarrer, arrêter, redémarrer un service (liste blanche) | M |
| FR-B03 | Consulter les logs d'un service en direct (tail) avec filtre | M |
| FR-B04 | Détecter un service tombé et le signaler | M |
| FR-B05 | Auto-réparation : redémarrage automatique avec compteur anti-boucle (ex. max 3 essais/10 min) | S |
| FR-B06 | Vérifier les ports en écoute et les rattacher à leur service | S |
| FR-B07 | Définir des vérifications de santé personnalisées (HTTP, TCP, commande) | S |
| FR-B08 | Déclarer de nouveaux services à superviser sans modifier le code | C |

### 7.3 Module C — Optimisation et maintenance

| ID | Exigence | Prio |
|---|---|---|
| FR-C01 | Nettoyage des caches, fichiers temporaires et anciens logs avec **aperçu avant suppression** (dry-run) | M |
| FR-C02 | Rotation et purge automatiques des logs selon une rétention configurable | M |
| FR-C03 | Profils d'énergie : *Performance*, *Équilibré*, *Éco*, personnalisables (intervalle de collecte, workers, services actifs) | M |
| FR-C04 | Planificateur de tâches de maintenance (cron-like) avec historique d'exécution | M |
| FR-C05 | Maintenance de la base (VACUUM/ANALYZE ou OPTIMIZE selon moteur, purge des anciennes métriques) | M |
| FR-C06 | Détection des processus gourmands avec suggestion d'action | S |
| FR-C07 | Mode **throttling thermique** : mise en pause des tâches lourdes au-dessus d'un seuil de température | S |
| FR-C08 | Mode **maintenance** : bannière, blocage des nouvelles opérations lourdes, sauvegarde avant redémarrage | S |
| FR-C09 | Prévision du type « disque plein dans X jours » par régression sur l'historique | C |
| FR-C10 | Recommandations automatiques (ex. « batterie à 100 % depuis 72 h, envisager une limite de charge ») | C |

### 7.4 Module D — Alertes et automatisation

| ID | Exigence | Prio |
|---|---|---|
| FR-D01 | Définir des règles d'alerte sur seuils (métrique, opérateur, valeur, durée) | M |
| FR-D02 | Notifier par Telegram, e-mail, ntfy et SMS (`termux-sms-send`) | M |
| FR-D03 | Gérer sévérité (info, avertissement, critique), accusé de réception et résolution | M |
| FR-D04 | Anti-spam : regroupement, délai entre répétitions, hystérésis | M |
| FR-D05 | Règles « si… alors… » : condition → action (redémarrer service, nettoyer, changer de profil, notifier) | S |
| FR-D06 | Plages horaires de silence (ne pas déranger la nuit sauf critique) | S |
| FR-D07 | Page d'historique des alertes avec filtres | M |
| FR-D08 | Test d'envoi de notification depuis l'interface | S |

**Seuils par défaut proposés**

| Métrique | Avertissement | Critique |
|---|---|---|
| Température CPU | ≥ 42 °C | ≥ 48 °C |
| Température batterie | ≥ 38 °C | ≥ 43 °C |
| Niveau batterie (sans charge) | ≤ 30 % | ≤ 15 % |
| Espace disque utilisé | ≥ 85 % | ≥ 95 % |
| RAM disponible | ≤ 15 % | ≤ 7 % |
| Service tombé | — | Immédiat |
| Perte de connectivité uplink | ≥ 1 min | ≥ 5 min |

### 7.5 Module E — Fonctions NAS

| ID | Exigence | Prio |
|---|---|---|
| FR-E01 | Explorateur de fichiers web : navigation, création de dossier, renommage, déplacement, suppression | M |
| FR-E02 | Upload (multi-fichiers, reprise en cas d'interruption) et téléchargement (support des requêtes `Range`) | M |
| FR-E03 | Aperçu de fichiers (images, PDF, texte, audio/vidéo en lecture directe) | S |
| FR-E04 | Corbeille avec restauration et purge automatique | M |
| FR-E05 | Cloisonnement : racines autorisées, aucune traversée de chemin, quotas par utilisateur | M |
| FR-E06 | Liens de partage temporaires (expiration, mot de passe optionnel, limite de téléchargements) | S |
| FR-E07 | Serveur WebDAV intégré pour montage depuis un PC ou un autre téléphone | S |
| FR-E08 | Partage SFTP ou SMB (via paquet Termux) selon faisabilité | C |
| FR-E09 | Sauvegardes planifiées (dossiers du téléphone, ou source distante vers le Pixel) avec rsync ou restic | S |
| FR-E10 | Rapport d'exécution des sauvegardes et vérification d'intégrité | S |
| FR-E11 | Détection de doublons par empreinte (hash) | C |
| FR-E12 | Gestion d'un disque USB-OTG : détection, point de montage, espace | C |

### 7.6 Module F — Sécurité et administration

| ID | Exigence | Prio |
|---|---|---|
| FR-F01 | Authentification par identifiant et mot de passe (hachage Argon2id) | M |
| FR-F02 | Authentification à deux facteurs (TOTP) | S |
| FR-F03 | Rôles et permissions (admin, opérateur, lecteur) | M |
| FR-F04 | Jetons d'accès courts + jeton de rafraîchissement révocable | M |
| FR-F05 | Journal d'audit : qui, quoi, quand, depuis quelle IP, résultat | M |
| FR-F06 | Limitation de débit et blocage temporaire après échecs de connexion | M |
| FR-F07 | Panneau « Exposition » : ports ouverts, services accessibles, tentatives échouées | S |
| FR-F08 | Gestion des sessions actives et révocation | S |
| FR-F09 | Sauvegarde chiffrée de la configuration et de la base, avec test de restauration | S |
| FR-F10 | Guide d'accès distant via WireGuard ou Tailscale (aucun port exposé à Internet) | S |

### 7.7 Module G — Intégration réseau (MikroTik / hotspot)

| ID | Exigence | Prio |
|---|---|---|
| FR-G01 | Connecteur MikroTik REST avec compte dédié à droits limités | C |
| FR-G02 | Afficher l'état de l'uplink, les clients DHCP/Wi-Fi, les entrées DNS statiques | C |
| FR-G03 | Module hotspot : sessions actives, vouchers, abonnés, statistiques | C |
| FR-G04 | Importer/relier l'application hotspot existante comme module optionnel | C |

### 7.8 Module H — Paramètres et rapports

| ID | Exigence | Prio |
|---|---|---|
| FR-H01 | Page de paramètres : intervalles, rétention, canaux de notification, thème, langue (FR/EN) | M |
| FR-H02 | Rapport hebdomadaire (résumé santé, incidents, tendances) en PDF ou par e-mail | S |
| FR-H03 | Export/import de la configuration | S |
| FR-H04 | Page « À propos / diagnostic » avec versions, état des dépendances, bouton « copier le diagnostic » | S |

---

## 8. Exigences non fonctionnelles

### 8.1 Performance

- Le collecteur ne doit pas dépasser 2 % de CPU en moyenne à un intervalle de 10 s.
- Les requêtes de graphiques sur 30 jours doivent répondre en moins de 500 ms grâce aux agrégats pré-calculés.
- Le front compilé ne dépasse pas 400 Ko compressés pour la page d'accueil.

### 8.2 Fiabilité

- Redémarrage automatique du backend en cas de crash (runit).
- Un échec de lecture d'un capteur ne doit jamais bloquer le reste de la collecte : chaque lecteur est isolé, avec délai maximum et valeur « indisponible ».
- Les données de métriques sont écrites par lots ; une perte de quelques secondes en cas de coupure est acceptable.

### 8.3 Sécurité

- Aucune commande shell libre exposée ; uniquement des actions nommées et paramétrées en liste blanche.
- Aucun secret dans les logs, les réponses d'API ou le dépôt de code.
- Chiffrement du trafic (TLS) pour tout accès hors réseau local.

### 8.4 Utilisabilité

- Interface responsive (mobile, tablette, bureau), utilisable à une main sur téléphone.
- Thème sombre par défaut, thème clair disponible.
- Accessibilité : contraste conforme WCAG AA, navigation au clavier.
- Internationalisation : français et anglais.

### 8.5 Maintenabilité

- Code typé (annotations Python vérifiées par mypy, TypeScript strict).
- Documentation OpenAPI générée automatiquement.
- Migrations de base versionnées.
- Journalisation structurée (JSON) avec niveaux configurables.

### 8.6 Portabilité

- Le même code doit pouvoir tourner sur un Linux classique (développement, tests) via une couche d'abstraction des « sources de métriques ».

### 8.7 Observabilité

- Endpoint de santé (`/api/v1/health`) et de métriques internes.
- Journal d'erreurs consultable depuis l'interface.

---

## 9. Architecture technique

### 9.1 Vue d'ensemble

```
┌──────────────────────────── Navigateur / PWA ────────────────────────────┐
│  React + TypeScript · TanStack Query · graphiques · thème sombre         │
└───────────────┬───────────────────────────────────────┬──────────────────┘
                │ HTTPS (REST + JSON)                    │ SSE / WebSocket
┌───────────────▼───────────────────────────────────────▼──────────────────┐
│                         Reverse proxy (nginx / Caddy)                    │
│        sert le front statique · proxifie /api · TLS · limites            │
└───────────────┬──────────────────────────────────────────────────────────┘
                │
┌───────────────▼──────────────────────────────────────────────────────────┐
│                    Backend Python (FastAPI + Uvicorn)                    │
│  API REST · Auth · RBAC · Audit · Temps réel · Gestionnaire d'actions    │
└───┬─────────────┬──────────────┬───────────────┬────────────────┬────────┘
    │             │              │               │                │
┌───▼────┐  ┌─────▼─────┐  ┌─────▼──────┐  ┌─────▼──────┐  ┌──────▼───────┐
│Collecteur│ │Planificateur│ │Moteur règles│ │Notifications│ │Gestionnaire  │
│ métriques│ │ (tâches)    │ │ & alertes   │ │ (Telegram…) │ │fichiers/NAS  │
└───┬────┘  └─────┬─────┘  └─────┬──────┘  └─────┬──────┘  └──────┬───────┘
    │             │              │               │                │
┌───▼─────────────▼──────────────▼───────────────▼────────────────▼────────┐
│                 Couche d'adaptation système (« providers »)              │
│  sysfs · psutil/lecture /proc · Termux:API · sv (runit) · rsync · ADB    │
└───────────────┬──────────────────────────────────────────────────────────┘
                │
        ┌───────▼────────┐          ┌──────────────────────────┐
        │ Base de données│          │ Connecteurs externes      │
        │ (SQLite/MariaDB)│         │ MikroTik REST · Telegram  │
        └────────────────┘          └──────────────────────────┘
```

### 9.2 Composants

| Composant | Rôle | Remarques |
|---|---|---|
| **Frontend React** | Interface, graphiques, PWA | Compilé en statique, servi par le reverse proxy |
| **API FastAPI** | Points d'entrée REST, authentification, validation | Asynchrone, schéma OpenAPI automatique |
| **Collecteur** | Échantillonne les métriques à intervalle régulier | Processus séparé ou tâche de fond ; lecteurs isolés avec délai maximum |
| **Planificateur** | Exécute les tâches de maintenance et sauvegardes | Basé sur APScheduler ; historique des exécutions |
| **Moteur de règles** | Évalue les conditions et déclenche alertes/actions | Évaluation à chaque cycle de collecte |
| **Notifications** | Envoie vers Telegram, e-mail, ntfy, SMS | File d'attente avec reprise sur erreur |
| **Gestionnaire d'actions** | Exécute les opérations sensibles en liste blanche | Chaque action est nommée, validée, auditée |
| **Gestionnaire de fichiers** | Opérations NAS cloisonnées | Chemins normalisés, quotas, corbeille |
| **Providers système** | Abstraction de la source des données | Implémentation Android/Termux et implémentation Linux pour le développement |

### 9.3 Pattern « Provider »

Chaque métrique est produite par un *provider* qui respecte la même interface :

```python
class MetricProvider(Protocol):
    name: str
    timeout_s: float

    async def collect(self) -> dict[str, float | int | str | None]: ...
    def available(self) -> bool: ...
```

Exemples : `CpuProvider`, `MemoryProvider`, `ThermalProvider`, `BatteryProvider` (via Termux:API), `StorageProvider`, `NetworkProvider`, `ServiceProvider` (via `sv`).
Un provider indisponible ou en échec renvoie `None` sans interrompre le cycle.

### 9.4 Flux de données temps réel

1. Le collecteur échantillonne toutes les *N* secondes.
2. Les valeurs sont gardées en mémoire (tampon circulaire) et diffusées aux clients connectés via SSE.
3. Un écrivain regroupe les échantillons et les enregistre en base par lots (ex. toutes les 30 s).
4. Des agrégats (moyenne, minimum, maximum) sont calculés par minute, par heure et par jour.
5. Le moteur de règles évalue les seuils sur chaque cycle.

### 9.5 Stratégie de rétention

| Granularité | Durée de conservation |
|---|---|
| Brut (5–10 s) | 24 heures |
| Agrégat 1 minute | 14 jours |
| Agrégat 1 heure | 1 an |
| Agrégat 1 jour | Illimité (très compact) |

### 9.6 Décisions d'architecture (ADR synthétiques)

| ADR | Décision | Justification |
|---|---|---|
| ADR-01 | FastAPI plutôt que Django ou Flask | Asynchrone, typé, OpenAPI natif, léger |
| ADR-02 | SQLite (mode WAL) par défaut, MariaDB/PostgreSQL optionnels | Zéro service supplémentaire, moins de RAM ; SQLAlchemy permet de changer de moteur |
| ADR-03 | SSE avant WebSocket | Plus simple, suffisant pour du flux descendant, reprise automatique côté navigateur |
| ADR-04 | Front compilé hors du téléphone | Évite d'installer Node et d'encombrer le téléphone |
| ADR-05 | Actions en liste blanche | Réduit drastiquement le risque d'exécution de commande arbitraire |
| ADR-06 | Pas de dépendance au root | Large compatibilité, risque réduit |
| ADR-07 | Couche provider abstraite | Développement et tests sur PC, déploiement sur téléphone |

---

## 10. Stack technologique

### 10.1 Backend (Python 3.11+)

| Domaine | Technologie | Usage |
|---|---|---|
| Framework web | **FastAPI** + **Uvicorn** | API REST, SSE, OpenAPI |
| Validation | **Pydantic v2** | Schémas d'entrée/sortie, configuration |
| ORM | **SQLAlchemy 2.x** (async) + **Alembic** | Modèles et migrations |
| Base de données | **SQLite (WAL)**, option MariaDB/PostgreSQL | Stockage |
| Planification | **APScheduler** | Tâches de maintenance, sauvegardes |
| Métriques système | Lecture de `/sys` et `/proc`, **psutil** si disponible | CPU, RAM, disque, réseau |
| Android | **Termux:API** (`termux-battery-status`, `termux-sms-send`, etc.) | Batterie, SMS, notifications |
| HTTP client | **httpx** | Telegram, ntfy, MikroTik REST |
| Sécurité | **argon2-cffi** ou équivalent, **PyJWT**, **pyotp** | Hachage, jetons, 2FA |
| Limitation de débit | **slowapi** ou middleware maison | Protection des routes sensibles |
| Journalisation | **structlog** ou `logging` JSON | Logs structurés |
| Tests | **pytest**, **pytest-asyncio**, **httpx** | Unitaires et intégration |
| Qualité | **ruff**, **mypy**, **pre-commit** | Style et typage |
| Fichiers | `aiofiles`, `pathlib` | Opérations NAS |
| WebDAV | **WsgiDAV** ou équivalent | Partage de fichiers (S) |

> **Point d'attention Termux** : certaines bibliothèques (celles qui s'appuient sur du code compilé) peuvent être lentes ou difficiles à installer. Chaque dépendance doit être validée sur le téléphone dès la phase 0, en privilégiant les paquets fournis par le dépôt Termux quand ils existent.

### 10.2 Frontend

| Domaine | Technologie | Usage |
|---|---|---|
| Langage | **TypeScript** (mode strict) | Fiabilité |
| Framework | **React 18+** | Interface |
| Outil de build | **Vite** | Compilation rapide, bundle léger |
| Routage | **React Router** | Navigation |
| Données serveur | **TanStack Query** | Cache, rafraîchissement, états de chargement |
| État local | **Zustand** | Préférences, thème |
| Styles | **Tailwind CSS** + composants **shadcn/ui** (Radix) | Design système cohérent et accessible |
| Graphiques | **uPlot** (séries temporelles denses) ou **Recharts** (simplicité) | Courbes CPU, température, batterie |
| Formulaires | **React Hook Form** + **Zod** | Validation |
| Temps réel | `EventSource` (SSE) | Flux de métriques |
| PWA | **vite-plugin-pwa** | Installation, cache hors-ligne partiel |
| i18n | **i18next** | FR/EN |
| Tests | **Vitest**, **Testing Library**, **Playwright** | Unitaires et bout en bout |
| Qualité | **ESLint**, **Prettier** | Style |

### 10.3 Infrastructure

| Domaine | Technologie |
|---|---|
| Supervision des processus | **runit** (`sv`) déjà en place |
| Reverse proxy | **nginx** (déjà présent) ou Caddy |
| Démarrage automatique | **Termux:Boot** |
| Accès distant | **WireGuard** ou **Tailscale** |
| Sauvegardes | **rsync**, **restic** |
| CI/CD | GitHub Actions (lint, tests, build du front, artefact de déploiement) |
| Conteneurs (développement) | Docker Compose optionnel sur PC |

### 10.4 Structure du dépôt

```
phonenas/
├── backend/
│   ├── app/
│   │   ├── main.py
│   │   ├── core/            # config, sécurité, logging, dépendances
│   │   ├── api/v1/          # routeurs : auth, system, services, alerts, files…
│   │   ├── models/          # modèles SQLAlchemy
│   │   ├── schemas/         # schémas Pydantic
│   │   ├── services/        # logique métier
│   │   ├── providers/       # android/, linux/, base.py
│   │   ├── collector/       # boucle de collecte, agrégation
│   │   ├── rules/           # moteur d'alertes et d'automatisation
│   │   ├── notifiers/       # telegram, email, ntfy, sms
│   │   ├── actions/         # liste blanche d'actions
│   │   ├── nas/             # fichiers, partages, sauvegardes
│   │   └── integrations/    # mikrotik/
│   ├── migrations/
│   ├── tests/
│   └── pyproject.toml
├── frontend/
│   ├── src/
│   │   ├── pages/           # Dashboard, Services, Alerts, Files…
│   │   ├── components/
│   │   ├── hooks/
│   │   ├── lib/             # client API, SSE, utilitaires
│   │   └── i18n/
│   ├── tests/
│   └── package.json
├── deploy/
│   ├── termux/              # scripts d'installation, services runit
│   ├── nginx/
│   └── docker-compose.dev.yml
├── docs/
└── README.md
```

---

## 11. Modèle de données

### 11.1 Entités principales

| Table | Rôle | Champs clés |
|---|---|---|
| `users` | Comptes | id, username, password_hash, role, totp_secret (chiffré), is_active, created_at |
| `sessions` | Sessions/jetons de rafraîchissement | id, user_id, token_hash, ip, user_agent, expires_at, revoked_at |
| `metric_raw` | Échantillons bruts | ts, metric_key, value |
| `metric_1m`, `metric_1h`, `metric_1d` | Agrégats | ts, metric_key, avg, min, max, count |
| `services` | Services supervisés | id, name, sv_name, check_type, check_target, auto_restart, enabled |
| `service_events` | Historique des états | id, service_id, state, reason, ts |
| `alert_rules` | Règles d'alerte | id, name, metric_key, operator, threshold, duration_s, severity, channels, enabled |
| `alerts` | Alertes déclenchées | id, rule_id, status (ouverte/acquittée/résolue), opened_at, acked_by, resolved_at, details |
| `automation_rules` | Règles « si… alors… » | id, name, condition (JSON), action, params (JSON), cooldown_s, enabled |
| `notification_channels` | Canaux | id, type, config (chiffrée), enabled |
| `notification_log` | Envois | id, channel_id, alert_id, status, error, ts |
| `scheduled_tasks` | Tâches planifiées | id, name, action, cron, params, enabled |
| `task_runs` | Exécutions | id, task_id, started_at, finished_at, status, output_summary |
| `power_profiles` | Profils d'énergie | id, name, settings (JSON), is_active |
| `file_roots` | Racines NAS autorisées | id, label, path, read_only |
| `quotas` | Quotas par utilisateur | user_id, root_id, max_bytes |
| `share_links` | Liens temporaires | id, token_hash, path, expires_at, password_hash, max_downloads, download_count |
| `backup_jobs` | Définition des sauvegardes | id, name, source, destination, tool, schedule, retention |
| `backup_runs` | Historique | id, job_id, started_at, finished_at, status, bytes, error |
| `audit_log` | Audit | id, ts, user_id, ip, action, target, status, details |
| `settings` | Paramètres clé/valeur | key, value (JSON) |

### 11.2 Indices et performances

- Index composite `(metric_key, ts)` sur chaque table de métriques.
- Partitionnement logique par purge périodique plutôt que par partition physique.
- Écritures par lots, transaction unique par lot, mode WAL activé.

### 11.3 Sécurité des données

- Secrets (jetons Telegram, mots de passe SMTP, secret TOTP) chiffrés au repos avec une clé dérivée d'un secret d'installation stocké hors base.
- Mots de passe et jetons de partage stockés sous forme de hachage uniquement.

---

## 12. Spécification de l'API

Préfixe : `/api/v1`. Format : JSON. Authentification : `Authorization: Bearer <jeton>`. Erreurs : format uniforme `{ "error": { "code": "...", "message": "..." } }`. Pagination : `?page=&per_page=`.

### 12.1 Authentification

| Méthode | Route | Description | Rôle |
|---|---|---|---|
| POST | `/auth/login` | Connexion (identifiant + mot de passe, code TOTP si activé) | public |
| POST | `/auth/refresh` | Renouvellement du jeton | authentifié |
| POST | `/auth/logout` | Déconnexion et révocation | authentifié |
| GET | `/auth/me` | Profil courant | authentifié |
| POST | `/auth/2fa/setup` | Génération du secret et du QR code | authentifié |
| POST | `/auth/2fa/verify` | Activation du TOTP | authentifié |
| GET | `/auth/sessions` | Sessions actives | authentifié |
| DELETE | `/auth/sessions/{id}` | Révocation | authentifié |

### 12.2 Système et métriques

| Méthode | Route | Description |
|---|---|---|
| GET | `/health` | Santé du service (public, minimal) |
| GET | `/system/overview` | Instantané : CPU, RAM, température, batterie, disque, réseau, uptime |
| GET | `/system/stream` | Flux SSE des métriques temps réel |
| GET | `/system/metrics?keys=&from=&to=&resolution=` | Séries historiques |
| GET | `/system/processes` | Processus (tri, filtre) |
| GET | `/system/battery` | Détail batterie |
| GET | `/system/storage` | Volumes et espace |
| GET | `/system/network` | Interfaces, débit, latence |
| GET | `/system/health-score` | Score de santé détaillé |
| GET | `/system/exposure` | Ports ouverts et services exposés |

### 12.3 Services

| Méthode | Route | Description | Rôle |
|---|---|---|---|
| GET | `/services` | Liste et état | lecteur |
| GET | `/services/{name}` | Détail et historique | lecteur |
| POST | `/services/{name}/actions/{start\|stop\|restart}` | Action sur un service | opérateur |
| GET | `/services/{name}/logs?lines=&follow=` | Logs (SSE si `follow`) | opérateur |
| POST | `/services` | Déclarer un service supervisé | admin |
| PATCH | `/services/{name}` | Modifier (auto-restart, vérification) | admin |

### 12.4 Optimisation et profils

| Méthode | Route | Description | Rôle |
|---|---|---|---|
| POST | `/optimize/cleanup/preview` | Aperçu (dry-run) du nettoyage | opérateur |
| POST | `/optimize/cleanup/run` | Exécution du nettoyage | opérateur |
| GET | `/optimize/recommendations` | Suggestions automatiques | lecteur |
| GET | `/power-profiles` | Liste des profils | lecteur |
| POST | `/power-profiles/{id}/activate` | Activation | admin |
| POST | `/maintenance/enable` / `/disable` | Mode maintenance | admin |

### 12.5 Alertes et automatisation

| Méthode | Route | Description |
|---|---|---|
| GET/POST | `/alert-rules` | Lister/créer des règles |
| PATCH/DELETE | `/alert-rules/{id}` | Modifier/supprimer |
| GET | `/alerts` | Historique et alertes ouvertes |
| POST | `/alerts/{id}/ack` | Acquitter |
| GET/POST | `/automation-rules` | Règles « si… alors… » |
| GET/POST | `/notification-channels` | Canaux |
| POST | `/notification-channels/{id}/test` | Envoi de test |

### 12.6 Tâches planifiées

| Méthode | Route | Description |
|---|---|---|
| GET/POST | `/tasks` | Lister/créer |
| PATCH/DELETE | `/tasks/{id}` | Modifier/supprimer |
| POST | `/tasks/{id}/run` | Exécuter maintenant |
| GET | `/tasks/{id}/runs` | Historique |

### 12.7 Fichiers (NAS)

| Méthode | Route | Description |
|---|---|---|
| GET | `/files/roots` | Racines accessibles |
| GET | `/files/list?root=&path=` | Contenu d'un dossier |
| GET | `/files/download?root=&path=` | Téléchargement (support `Range`) |
| POST | `/files/upload` | Upload (multipart, reprise) |
| POST | `/files/mkdir` · `/files/move` · `/files/rename` | Opérations |
| DELETE | `/files` | Suppression vers corbeille |
| GET/POST | `/files/trash` · `/files/trash/restore` | Corbeille |
| POST/GET/DELETE | `/shares` | Liens de partage |
| GET | `/s/{token}` | Accès public à un partage |
| GET/POST | `/backups/jobs` | Définir les sauvegardes |
| POST | `/backups/jobs/{id}/run` | Lancer maintenant |
| GET | `/backups/runs` | Historique |

### 12.8 Administration et audit

| Méthode | Route | Description | Rôle |
|---|---|---|---|
| GET/POST/PATCH | `/users` | Gestion des comptes | admin |
| GET | `/audit?from=&to=&user=&action=` | Journal d'audit | admin |
| GET/PUT | `/settings` | Paramètres | admin |
| GET | `/reports/weekly` | Rapport hebdomadaire | admin |
| GET | `/diagnostics` | Informations de diagnostic | admin |

### 12.9 Intégration MikroTik (optionnel)

| Méthode | Route | Description |
|---|---|---|
| GET | `/network/mikrotik/status` | Ressource, version, uptime |
| GET | `/network/mikrotik/clients` | Clients DHCP / Wi-Fi |
| GET | `/network/mikrotik/hotspot/active` | Sessions hotspot actives |
| GET | `/network/mikrotik/dns` | Entrées DNS statiques |

### 12.10 Exemple de réponse

```json
GET /api/v1/system/overview
{
  "ts": "2026-11-30T10:15:30Z",
  "cpu": { "percent": 12.4, "freq_mhz": 1900, "temp_c": 38.5 },
  "memory": { "total_mb": 3840, "used_mb": 2102, "available_mb": 1738 },
  "battery": { "percent": 87, "status": "charging", "temp_c": 31.2, "health": "good" },
  "storage": [{ "mount": "/data", "total_gb": 56, "used_gb": 31.4, "percent": 56 }],
  "network": { "rx_kbps": 120, "tx_kbps": 45, "latency_ms": 18, "wifi_rssi": -52 },
  "uptime_s": 864000,
  "health_score": 91
}
```

---

## 13. Interface utilisateur (UX/UI)

### 13.1 Principes

- **Clarté d'abord** : l'état global se lit en moins de 5 secondes.
- **Couleurs sémantiques** : vert (sain), orange (attention), rouge (critique), toujours doublées d'une icône ou d'un texte.
- **Actions sensibles confirmées** et réversibles quand c'est possible.
- **Mobile-first** : cartes empilées, barre de navigation inférieure sur petit écran.

### 13.2 Plan de navigation

| Page | Contenu |
|---|---|
| **Tableau de bord** | Score de santé, cartes CPU/RAM/température/batterie/disque/réseau, services, alertes ouvertes, mini-graphiques |
| **Monitoring** | Graphiques détaillés, sélecteur de période, comparaison de métriques, export CSV |
| **Services** | Liste avec état, boutons start/stop/restart, logs en direct, historique des incidents |
| **Optimisation** | Aperçu du nettoyage, profils d'énergie, recommandations, mode maintenance |
| **Alertes** | Règles, alertes ouvertes, historique, canaux de notification |
| **Automatisation** | Éditeur visuel de règles « si… alors… », tâches planifiées |
| **Fichiers** | Explorateur, upload, aperçu, corbeille, liens de partage |
| **Sauvegardes** | Jobs, planification, historique, restauration |
| **Réseau** | Uplink, clients, DNS, module hotspot |
| **Sécurité** | Exposition, sessions, tentatives échouées, journal d'audit |
| **Paramètres** | Intervalles, rétention, thème, langue, utilisateurs, rapport hebdomadaire |

### 13.3 Maquette textuelle du tableau de bord

```
┌──────────────────────────────────────────────────────────────┐
│ PhoneNAS            [Profil: Équilibré ▾]        [🔔 2] [👤]  │
├──────────────────────────────────────────────────────────────┤
│  Santé 91/100  ● Tout va bien          Uptime 10 j 02 h       │
├───────────────┬───────────────┬───────────────┬──────────────┤
│ CPU  12 %     │ RAM  55 %     │ Temp  38,5 °C │ Batt  87 % ⚡ │
│ ▁▂▂▃▂▂▃▂      │ ▃▃▄▄▄▄▅▄      │ ▂▂▂▃▃▂▂▂      │ ▇▇▇▇▇▇▇▇     │
├───────────────┴───────┬───────┴───────────────┴──────────────┤
│ Stockage  56 %        │ Réseau ↓120 kb/s ↑45 kb/s · 18 ms     │
├───────────────────────┴──────────────────────────────────────┤
│ Services : nginx ● · api ● · collector ● · scheduler ● · db ● │
├──────────────────────────────────────────────────────────────┤
│ Alertes ouvertes : ⚠ Température batterie 39 °C (depuis 12 m) │
└──────────────────────────────────────────────────────────────┘
```

### 13.4 Éléments d'interaction

- **Graphiques** : survol détaillé, sélection de plage, légende cliquable.
- **Logs** : défilement automatique avec bouton pause, recherche, coloration par niveau.
- **Éditeur de règles** : constructeur par blocs (condition, durée, action) avec aperçu en langage naturel (« Si la température CPU dépasse 45 °C pendant 2 min, alors passer en profil Éco et notifier »).
- **Écran du téléphone** : mode « salle de contrôle » plein écran, thème à fort contraste.

---

## 14. Sécurité

### 14.1 Modèle de menace (synthèse)

| Menace | Impact | Contre-mesure |
|---|---|---|
| Accès non autorisé au panneau | Prise de contrôle du serveur | Mots de passe forts (Argon2id), 2FA, limitation de débit, jetons courts |
| Exécution de commande arbitraire | Compromission du téléphone | Aucune commande libre, actions en liste blanche, arguments validés |
| Traversée de chemin (NAS) | Lecture de fichiers sensibles | Normalisation des chemins, racines autorisées, refus des liens symboliques sortants |
| Fuite de secrets | Détournement des canaux, du routeur | Chiffrement au repos, aucun secret dans les logs ni les réponses |
| Exposition Internet | Attaques automatisées | Accès distant uniquement via VPN, aucun port ouvert côté box |
| Déni de service local | Téléphone saturé | Limites de débit, taille maximale d'upload, quotas |
| Vol du téléphone | Accès aux données | Chiffrement du stockage Android, verrouillage, sauvegardes chiffrées hors site |
| Compte routeur trop puissant | Dommages réseau | Compte MikroTik dédié aux droits minimaux |

### 14.2 Mesures détaillées

- **Authentification** : Argon2id, politique de mot de passe, verrouillage progressif, TOTP.
- **Autorisation** : contrôle d'accès par rôle appliqué côté serveur sur chaque route.
- **Transport** : TLS dès qu'on sort du réseau local ; en-têtes de sécurité (HSTS, CSP, `X-Content-Type-Options`, `Referrer-Policy`).
- **CORS** : liste d'origines autorisées stricte.
- **Entrées** : validation Pydantic systématique, requêtes paramétrées via l'ORM.
- **Uploads** : taille maximale, noms nettoyés, aucun fichier exécuté.
- **Audit** : toute action sensible est journalisée et non modifiable depuis l'interface.
- **Secrets** : variables d'environnement ou fichier de configuration en permissions `600`, jamais dans le dépôt.
- **Dépendances** : audit régulier (`pip-audit`, `npm audit`), versions figées.
- **Sauvegardes** : chiffrées, avec test de restauration périodique.
- **Exposition** : le panneau « Exposition » compare les ports ouverts réels à une liste attendue et alerte sur tout écart.

### 14.3 Actions sensibles — principe de la liste blanche

Chaque action est déclarée dans le code avec : un nom, un rôle minimal, un schéma de paramètres, une commande ou fonction fixe, un délai maximal et un niveau de confirmation.

```python
ACTIONS = {
    "service.restart": Action(role="operator", params=ServiceParams, timeout=20),
    "cleanup.run":     Action(role="operator", params=CleanupParams, timeout=300),
    "profile.activate": Action(role="admin",   params=ProfileParams, timeout=10),
}
```

Aucune route ne reçoit jamais de texte à passer tel quel à un shell.

---

## 15. Déploiement et exploitation

### 15.1 Environnements

| Environnement | Usage | Particularités |
|---|---|---|
| Développement (PC) | Code, tests | Providers « Linux » ou simulés, Docker Compose optionnel |
| Test (téléphone) | Validation sur matériel réel | Données de test, alertes de test |
| Production (téléphone) | Usage quotidien | Services runit, sauvegardes actives |

### 15.2 Procédure de déploiement (cible)

1. Compiler le front sur le PC (`npm run build`) et produire l'artefact statique.
2. Transférer l'artefact et le backend sur le téléphone (rsync/scp).
3. Installer les dépendances Python dans un environnement virtuel Termux.
4. Appliquer les migrations (`alembic upgrade head`).
5. Déclarer les services runit : `phonenas-api`, `phonenas-collector`, `phonenas-scheduler`.
6. Recharger nginx pour servir le front et proxifier `/api`.
7. Vérifier `/api/v1/health`, puis exécuter la liste de contrôle post-déploiement.

### 15.3 Services runit prévus

| Service | Commande | Remarque |
|---|---|---|
| `phonenas-api` | `uvicorn app.main:app --host 127.0.0.1 --port 8000` | Derrière nginx |
| `phonenas-collector` | `python -m app.collector` | Boucle de collecte |
| `phonenas-scheduler` | `python -m app.scheduler` | Tâches planifiées |

### 15.4 Résilience Android

- `termux-wake-lock` activé au démarrage.
- Exclusion de Termux de l'optimisation de batterie.
- Termux:Boot pour relancer les services après redémarrage.
- Chien de garde : un petit contrôleur vérifie que le collecteur écrit bien des données récentes et relance sinon.

### 15.5 Sauvegarde et restauration

- Sauvegarde quotidienne de la base et de la configuration, chiffrée, conservée localement et copiée hors du téléphone.
- Procédure de restauration documentée et testée trimestriellement.
- **Rollback** de version : conserver les deux dernières versions déployées et les scripts de bascule.

### 15.6 Documentation livrée

- Guide d'installation pas à pas sur Termux.
- Guide d'exploitation (alertes, dépannage courant).
- Documentation d'API (OpenAPI).
- Guide de sécurité et d'accès distant.
- Guide de contribution.

---

## 16. Stratégie de tests

| Niveau | Outils | Cible |
|---|---|---|
| Unitaires backend | pytest | Providers, moteur de règles, calcul du score, validation des chemins |
| Intégration backend | pytest + base de test + httpx | Routes, authentification, permissions, migrations |
| Contrats d'API | OpenAPI + tests de schéma | Cohérence front/back |
| Unitaires front | Vitest + Testing Library | Composants, hooks, formatage |
| Bout en bout | Playwright | Connexion, dashboard, redémarrage d'un service, création de règle |
| Sécurité | pip-audit, npm audit, tests d'autorisation, tests de traversée de chemin | Absence de régression |
| Charge légère | locust ou k6 | Dashboard avec 5 clients simultanés |
| Terrain | Sur le Pixel | Stabilité 72 h, surchauffe simulée, coupure Wi-Fi, redémarrage |

**Scénarios de recette clés**

| ID | Scénario | Résultat attendu |
|---|---|---|
| RC-01 | Arrêt volontaire d'un service | Détection ≤ 30 s, alerte envoyée, redémarrage automatique si activé |
| RC-02 | Température simulée au-dessus du seuil | Alerte, throttling des tâches lourdes |
| RC-03 | Disque rempli à 90 % | Alerte et proposition de nettoyage |
| RC-04 | Tentative de lecture `../../etc` via l'API fichiers | Refus et entrée d'audit |
| RC-05 | Rôle lecteur tentant un redémarrage | Refus 403 |
| RC-06 | Coupure du Wi-Fi 5 min | Reprise propre, aucune perte de service |
| RC-07 | Redémarrage du téléphone | Retour automatique de tous les services |
| RC-08 | Restauration d'une sauvegarde sur une installation vierge | Application fonctionnelle et données retrouvées |

---

## 17. Planning et feuille de route

### 17.1 Phases

| Phase | Contenu | Durée estimée | Livrable |
|---|---|---|---|
| **Phase 0 — Cadrage et faisabilité** | Valider les dépendances Python sur Termux, lire les capteurs réels, choisir SQLite/MariaDB, prototypes de providers | 1 semaine | Rapport de faisabilité, dépôt initialisé |
| **Phase 1 — MVP Monitoring** | Authentification, collecteur, dashboard temps réel, historique 24 h, état des services, alerte Telegram | 2 à 3 semaines | MVP déployé sur le Pixel |
| **Phase 2 — Administration et optimisation** | Actions sur services, nettoyage avec aperçu, profils d'énergie, tâches planifiées, règles d'alerte complètes, rôles, audit | 3 semaines | Version 0.2 |
| **Phase 3 — NAS** | Explorateur de fichiers, corbeille, liens de partage, WebDAV, sauvegardes | 3 à 4 semaines | Version 0.3 |
| **Phase 4 — Sécurité et accès distant** | 2FA, panneau d'exposition, VPN documenté, sauvegarde chiffrée, durcissement | 2 semaines | Version 0.4 |
| **Phase 5 — Intégration réseau** | Connecteur MikroTik, module hotspot, rapports hebdomadaires | 2 semaines | Version 0.5 |
| **Phase 6 — Stabilisation** | Tests terrain 72 h+, correction, documentation finale, PWA peaufinée | 2 semaines | Version 1.0 |

Durée totale estimée : **15 à 17 semaines** pour un développeur travaillant à temps partiel soutenu ; le MVP seul peut être atteint en 4 semaines.

### 17.2 Jalons

| Jalon | Critère de validation |
|---|---|
| J1 | Faisabilité validée : toutes les dépendances installables sur le Pixel |
| J2 | MVP : dashboard temps réel et alerte Telegram fonctionnels |
| J3 | Administration : un service peut être redémarré depuis l'interface avec audit |
| J4 | NAS : fichier envoyé, partagé, sauvegardé et restauré |
| J5 | Sécurité : liste de contrôle de durcissement validée |
| J6 | Version 1.0 : stabilité 7 jours sans intervention |

### 17.3 Backlog MVP (extrait)

1. Initialiser le dépôt, la CI, les conventions.
2. Définir l'interface `MetricProvider` et les providers CPU, RAM, thermique, batterie, stockage, réseau.
3. Écrire le collecteur avec tampon circulaire et écriture par lots.
4. Créer le modèle de données et les migrations.
5. Implémenter l'authentification et les rôles.
6. Exposer `/system/overview`, `/system/stream`, `/system/metrics`.
7. Construire le tableau de bord React et les graphiques.
8. Lister les services `sv` et leur état.
9. Implémenter une règle d'alerte simple et l'envoi Telegram.
10. Déployer sur le Pixel et mesurer la consommation.

---

## 18. Risques et mitigations

| ID | Risque | Probabilité | Impact | Mitigation |
|---|---|---|---|---|
| R1 | Dépendance Python impossible ou très lente à installer sur Termux | Moyenne | Élevé | Phase 0 de validation, alternatives en Python pur, paquets du dépôt Termux |
| R2 | Capteurs inaccessibles selon la version d'Android | Moyenne | Moyen | Providers multiples avec repli, affichage « indisponible » propre |
| R3 | Android tue les services | Élevée | Élevé | Wake lock, exclusions, Termux:Boot, chien de garde |
| R4 | Surchauffe ou gonflement de la batterie | Moyenne | Élevé | Alertes de température, throttling, recommandation de limite de charge, surveillance de la santé batterie |
| R5 | Usure du stockage par écritures fréquentes | Moyenne | Moyen | Écriture par lots, rétention, logs limités |
| R6 | L'outil de supervision consomme trop | Moyenne | Moyen | Budgets de ressources, profil Éco, mesure continue |
| R7 | Faille de sécurité (exécution de commande, traversée de chemin) | Faible | Critique | Liste blanche, tests dédiés, revue de sécurité, audit de dépendances |
| R8 | Exposition accidentelle sur Internet | Faible | Critique | Panneau d'exposition, VPN, documentation claire |
| R9 | Perte de données NAS (téléphone défaillant) | Moyenne | Élevé | Sauvegardes hors téléphone, message clair : le téléphone n'est pas un stockage unique |
| R10 | Dépassement de planning | Moyenne | Moyen | Priorisation MoSCoW, MVP court, livraisons incrémentales |
| R11 | Perte de la session ou du routeur lors des tests réseau | Faible | Moyen | Rollback prêt avant toute modification, compte routeur dédié |

---

## 19. Évolutions futures

- **Multi-appareils** : superviser plusieurs téléphones ou mini-serveurs depuis un seul panneau (agents légers + concentrateur).
- **Application Android compagnon** pour les notifications natives et le contrôle de la charge.
- **Intégration domotique** : prise connectée pour limiter la charge à 80 % automatiquement.
- **Moteur de prévision** plus avancé (batterie, stockage, charge).
- **Plugins** : modules additionnels chargés dynamiquement.
- **Gestion de médias** : galerie de photos, lecteur musique/vidéo, indexation.
- **Export Prometheus/Grafana** pour les utilisateurs avancés.
- **Mode multi-utilisateurs avancé** avec espaces privés et quotas fins.

---

## 20. Annexes

### 20.1 Glossaire

| Terme | Définition |
|---|---|
| **Termux** | Émulateur de terminal et environnement Linux pour Android, sans root |
| **runit / sv** | Système de supervision de processus utilisé par Termux pour gérer les services |
| **Provider** | Module qui lit une source de données système derrière une interface commune |
| **SSE** | *Server-Sent Events*, flux unidirectionnel serveur vers navigateur |
| **PWA** | *Progressive Web App*, application web installable |
| **RBAC** | Contrôle d'accès basé sur les rôles |
| **TOTP** | Mot de passe à usage unique basé sur le temps (2FA) |
| **WAL** | *Write-Ahead Logging*, mode de journalisation de SQLite |
| **Dry-run** | Simulation d'une action sans l'exécuter |
| **Throttling** | Réduction volontaire de l'activité pour limiter la chaleur ou la charge |

### 20.2 Exemple de configuration

```toml
# config.toml (permissions 600, hors dépôt)
[server]
host = "127.0.0.1"
port = 8000

[collector]
interval_s = 10
batch_write_s = 30

[retention]
raw_hours = 24
minute_days = 14
hour_days = 365

[thresholds]
cpu_temp_warn_c = 42
cpu_temp_crit_c = 48
disk_warn_pct = 85
disk_crit_pct = 95

[notifications]
quiet_hours = "23:00-07:00"
```

### 20.3 Exemple de règle d'automatisation

```json
{
  "name": "Surchauffe CPU",
  "condition": { "metric": "cpu.temp_c", "op": ">=", "value": 45, "for_s": 120 },
  "actions": [
    { "type": "power_profile.activate", "profile": "eco" },
    { "type": "notify", "channels": ["telegram"], "severity": "warning" }
  ],
  "cooldown_s": 900
}
```

### 20.3 bis Calcul du score de santé (proposition)

| Composante | Poids | Règle |
|---|---|---|
| Température | 25 % | 100 sous 38 °C, décroissance linéaire jusqu'à 0 à 50 °C |
| Batterie | 20 % | Niveau, santé, température, durée à 100 % |
| Stockage | 20 % | 100 sous 70 % d'usage, 0 à 98 % |
| Services | 20 % | Proportion de services sains et nombre de redémarrages récents |
| Mémoire | 10 % | Mémoire disponible |
| Réseau | 5 % | Perte de paquets et latence |

### 20.4 Liste de contrôle de mise en production

- [ ] Mots de passe administrateur forts et 2FA activée
- [ ] Aucun port ouvert vers Internet
- [ ] Accès distant via VPN testé
- [ ] Sauvegarde chiffrée réalisée et restauration testée
- [ ] Alertes de test reçues sur chaque canal
- [ ] Wake lock et exclusion batterie actifs
- [ ] Redémarrage complet du téléphone testé
- [ ] Rétention et rotation des logs configurées
- [ ] Journal d'audit vérifié
- [ ] Documentation d'exploitation remise

### 20.5 Critères d'acceptation globaux

Le projet est accepté lorsque :

1. Toutes les exigences **M** sont livrées et testées.
2. Le système fonctionne 7 jours consécutifs sans intervention manuelle.
3. Les KPI de la section 3.2 sont atteints sur le Pixel 2 XL.
4. Aucune vulnérabilité critique ou élevée n'est ouverte.
5. La documentation d'installation permet une réinstallation complète par une tierce personne.

---

*Fin du document.*
