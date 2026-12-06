# SUIVI_PROJET — PhoneNAS

> Fichier de référence unique : checklist, journal, modifications et décisions.
> Cahier des charges de référence : `CAHIER_DES_CHARGES_PhoneNAS.md` (v1.0, 2026-11-30).
> Ne jamais cocher sans preuve (test vert, sortie de commande, commit, fichier). Ne jamais supprimer l'historique : on corrige par une nouvelle entrée.
> Statuts : `À FAIRE` · `EN COURS` · `FAIT` · `PARTIEL` · `BLOQUÉ` · `REPORTÉ` · `ABANDONNÉ`
> Priorités MoSCoW : **M** = Must (indispensable) · **S** = Should (important) · **C** = Could (souhaitable)

---

## 1. Tableau de bord

| Élément | Valeur |
|---|---|
| Version courante | 0.2.0 — développement Phase 2 livré, pas de déploiement matériel attesté |
| Phase courante | Livraison démo mock multi-modules sur Vercel ; projet opérationnel phase4 EN COURS, vérifications physiques hors périmètre démo |
| Dernière mise à jour | 2026-11-30 |
| Avancement global | Phases 1–3 : logiciel validé PC/mock ; Phase 3 clôturée avec réserve E08 BLOQUÉ (PHO-6) acceptée ; matériel REPORTÉ ; phase 4 EN COURS, phases 5–6 À FAIRE |
| Prochaine action | Tester la démo mock déployée https://phonenas-mock-demo.vercel.app ; vérifications physiques exclues par demande utilisateur. Backlog opérationnel distinct, réserve E08 maintenue. |
| Bloquants | J1 PARTIEL : `pydantic-core` sans wheel Android (Rust refusé par rustup) ; `argon2-cffi` non validé (build interrompu ~10 min) ; capteurs sysfs/`/proc` majoritairement illisibles (R2) ; Termux:API absente. Historique `origin/main` squashé réconcilié (merge `ours`, commit 2110819) |

| Phase | Avancement | Jalon | Statut |
|---|---|---|---|
| 0 — Cadrage et faisabilité | 60 % | J1 | EN COURS — exécution Pixel faite le 2026-11-30 |
| 1 — MVP Monitoring | recette PC/mock acquise | J2 | PARTIEL — matériel REPORTÉ, finitions en Phase 6 |
| 2 — Administration et optimisation | développement + recette PC/mock complets, y compris Should/Could ; effets matériels REPORTÉS | J3 simulé validé ; réel REPORTÉ | FAIT (périmètre PC/mock autorisé) |
| 3 — NAS | logiciel M/S validé PC/mock ; réserve E08 acceptée (service BLOQUÉ/PHO-6) | J4 PC/mock démontré ; physique REPORTÉ | FAIT — logiciel avec réserve explicite |
| 4 — Sécurité et accès distant | TOTP/sessions/durcissement et chiffrement/restauration validés PC/CI ; exposition démontrée en mock séparé, fournisseur opérationnel ouvert | J5 non acquis | EN COURS |
| 5 — Intégration réseau (MikroTik/hotspot) | 0 % | — | À FAIRE |
| 6 — Stabilisation et 1.0 | 0 % | J6 | À FAIRE |

**Critères d'acceptation globaux (§20.5 du cahier)** : toutes les exigences **M** livrées et testées · 7 jours sans intervention · KPI §3.2 atteints · aucune vulnérabilité critique/élevée ouverte · installation rejouable par un tiers grâce à la documentation.

---

## 2. Checklist des exigences fonctionnelles

### 2.1 Module A — Monitoring système (Phase 1)

| ID | Exigence (résumé) | Prio | Phase | Statut | Preuve | Date |
|---|---|---|---|---|---|---|
| FR-A01 | CPU global et par cœur avec fréquence courante | M | 1 | À FAIRE | | |
| FR-A02 | RAM utilisée/libre/cache et swap | M | 1 | À FAIRE | | |
| FR-A03 | Températures (CPU, batterie, capteurs thermiques) | M | 1 | À FAIRE | | |
| FR-A04 | Batterie : niveau, charge, température, tension, courant, santé | M | 1 | À FAIRE | | |
| FR-A05 | Espace disque (interne, carte, USB-OTG) en % et en Gio libres | M | 1 | À FAIRE | | |
| FR-A06 | Débit réseau entrant/sortant, latence vers cible configurable, qualité Wi-Fi | M | 1 | À FAIRE | | |
| FR-A07 | Liste des processus avec CPU/RAM, triable et filtrable | S | 1 | À FAIRE | | |
| FR-A08 | Uptime et charge moyenne | S | 1 | À FAIRE | | |
| FR-A09 | Score de santé 0–100 avec détail des composantes | S | 1 | À FAIRE | | |
| FR-A10 | État disque USB (SMART si disponible) | C | 1 | À FAIRE | | |
| FR-A11 | Rafraîchissement temps réel du dashboard via SSE/WebSocket | M | 1 | À FAIRE | | |
| FR-A12 | Historique en graphiques (1 h/24 h/7 j/30 j) avec zoom et export CSV | M | 1 | À FAIRE | | |

### 2.2 Module B — Gestion des services

| ID | Exigence (résumé) | Prio | Phase | Statut | Preuve | Date |
|---|---|---|---|---|---|---|
| FR-B01 | Lister les services `sv` avec état, PID, durée de fonctionnement | M | 1 | À FAIRE | | |
| FR-B02 | Démarrer / arrêter / redémarrer un service (liste blanche) | M | 2 | FAIT | PC/mock : test_auth.py + ServicesPanel.test.tsx ; matrice docs/RECETTE_PHASE2.md ; matériel REPORTÉ | 2026-11-30 |
| FR-B03 | Logs d'un service en direct (tail) avec filtre | M | 2 | FAIT | PC/mock : test_service_logs.py + test_log_parsers.py ; matrice docs/RECETTE_PHASE2.md ; matériel REPORTÉ | 2026-11-30 |
| FR-B04 | Détecter un service tombé et le signaler | M | 1 | À FAIRE | | |
| FR-B05 | Auto-réparation : redémarrage auto avec compteur anti-boucle (max 3 essais/10 min) | S | 2 | FAIT | PC/mock : test_auto_repair.py ; matrice docs/RECETTE_PHASE2.md ; matériel REPORTÉ | 2026-11-30 |
| FR-B06 | Vérifier les ports en écoute et les rattacher à leur service | S | 2 | FAIT | PC/mock : test_service_ports.py + ServicePortsPanel.test.tsx ; matrice docs/RECETTE_PHASE2.md ; matériel REPORTÉ | 2026-11-30 |
| FR-B07 | Vérifications de santé personnalisées (HTTP, TCP, commande) | S | 2 | FAIT | PC/mock : test_custom_checks.py + DiagnosticsPanel.test.tsx ; matrice docs/RECETTE_PHASE2.md ; matériel REPORTÉ | 2026-11-30 |
| FR-B08 | Déclarer de nouveaux services sans modifier le code | C | 2 | FAIT | PC/mock : test_advisory.py (déclaration/visibilité) + ADMINISTRATION_SERVICES.md ; matrice docs/RECETTE_PHASE2.md ; matériel REPORTÉ | 2026-11-30 |

### 2.3 Module C — Optimisation et maintenance

| ID | Exigence (résumé) | Prio | Phase | Statut | Preuve | Date |
|---|---|---|---|---|---|---|
| FR-C01 | Nettoyage caches/temporaires/logs avec aperçu avant suppression (dry-run) | M | 2 | FAIT | PC/mock : test_cleanup.py + MaintenancePanel.test.tsx ; matrice docs/RECETTE_PHASE2.md ; matériel REPORTÉ | 2026-11-30 |
| FR-C02 | Rotation et purge automatiques des logs (rétention configurable) | M | 2 | FAIT | PC/mock : test_managed_logs.py ; matrice docs/RECETTE_PHASE2.md ; matériel REPORTÉ | 2026-11-30 |
| FR-C03 | Profils d'énergie Performance / Équilibré / Éco personnalisables | M | 2 | FAIT | PC/mock : test_power.py + MaintenancePanel.test.tsx ; matrice docs/RECETTE_PHASE2.md ; matériel REPORTÉ | 2026-11-30 |
| FR-C04 | Planificateur de tâches de maintenance (cron-like) avec historique | M | 2 | FAIT | PC/mock : test_scheduler.py ; matrice docs/RECETTE_PHASE2.md ; matériel REPORTÉ | 2026-11-30 |
| FR-C05 | Maintenance de la base (VACUUM/ANALYZE) et purge des anciennes métriques | M | 2 | FAIT | PC/mock : test_scheduler.py + test_metric_store.py ; matrice docs/RECETTE_PHASE2.md ; matériel REPORTÉ | 2026-11-30 |
| FR-C06 | Détection des processus gourmands avec suggestion d'action | S | 2 | FAIT | PC/mock : test_advisory.py + DiagnosticsPanel.test.tsx ; matrice docs/RECETTE_PHASE2.md ; matériel REPORTÉ | 2026-11-30 |
| FR-C07 | Throttling thermique : pause des tâches lourdes au-dessus d'un seuil | S | 2 | FAIT | PC/mock : test_power.py + test_maintenance_mode.py ; matrice docs/RECETTE_PHASE2.md ; matériel REPORTÉ | 2026-11-30 |
| FR-C08 | Mode maintenance : bannière, blocage des opérations lourdes, sauvegarde avant redémarrage | S | 2 | FAIT | PC/mock : test_maintenance_mode.py + MaintenanceModePanel.test.tsx ; matrice docs/RECETTE_PHASE2.md ; matériel REPORTÉ | 2026-11-30 |
| FR-C09 | Prévision « disque plein dans X jours » par régression | C | 2 | FAIT | PC/mock : test_advisory.py (régression/intégration SQLite) ; matrice docs/RECETTE_PHASE2.md ; matériel REPORTÉ | 2026-11-30 |
| FR-C10 | Recommandations automatiques (ex. batterie à 100 % depuis 72 h) | C | 2 | FAIT | PC/mock : test_advisory.py (72 h/température/disque/périmé) ; matrice docs/RECETTE_PHASE2.md ; matériel REPORTÉ | 2026-11-30 |

### 2.4 Module D — Alertes et automatisation

| ID | Exigence (résumé) | Prio | Phase | Statut | Preuve | Date |
|---|---|---|---|---|---|---|
| FR-D01 | Règles d'alerte sur seuils (métrique, opérateur, valeur, durée) | M | 1 | FAIT | PC/mock : test_alert_rules.py + AlertsPanel.test.tsx ; matrice docs/RECETTE_PHASE2.md ; matériel REPORTÉ | 2026-11-30 |
| FR-D02 | Notification Telegram, e-mail, ntfy et SMS (`termux-sms-send`) | M | 1→2 | FAIT | PC/mock : test_notification_channels.py (quatre transports mockés) ; matrice docs/RECETTE_PHASE2.md ; matériel REPORTÉ | 2026-11-30 |
| FR-D03 | Sévérité (info/avertissement/critique), accusé de réception, résolution | M | 2 | FAIT | PC/mock : test_alert_rules.py + AlertsPanel.test.tsx ; matrice docs/RECETTE_PHASE2.md ; matériel REPORTÉ | 2026-11-30 |
| FR-D04 | Anti-spam : regroupement, délai entre répétitions, hystérésis | M | 1 | FAIT | PC/mock : test_alert_rules.py (déduplication/cooldown/hystérésis) ; matrice docs/RECETTE_PHASE2.md ; matériel REPORTÉ | 2026-11-30 |
| FR-D05 | Règles « si… alors… » : condition → action (restart, nettoyage, profil, notification) | S | 2 | FAIT | PC/mock : test_automations.py + AutomationsPanel.test.tsx ; matrice docs/RECETTE_PHASE2.md ; matériel REPORTÉ | 2026-11-30 |
| FR-D06 | Plages horaires de silence (sauf alerte critique) | S | 2 | FAIT | PC/mock : test_alert_rules.py (silence UTC/critique) ; matrice docs/RECETTE_PHASE2.md ; matériel REPORTÉ | 2026-11-30 |
| FR-D07 | Page d'historique des alertes avec filtres | M | 1 | FAIT | PC/mock : test_alert_rules.py + AlertsPanel.test.tsx ; matrice docs/RECETTE_PHASE2.md ; matériel REPORTÉ | 2026-11-30 |
| FR-D08 | Test d'envoi de notification depuis l'interface | S | 2 | FAIT | PC/mock : test_notification_tests.py + NotificationTestPanel.test.tsx ; matrice docs/RECETTE_PHASE2.md ; matériel REPORTÉ | 2026-11-30 |

> Seuils par défaut proposés (§7.4 du cahier) : CPU ≥ 42 °C / ≥ 48 °C · batterie ≥ 38 °C / ≥ 43 °C · batterie ≤ 30 % / ≤ 15 % (sans charge) · disque ≥ 85 % / ≥ 95 % · RAM dispo ≤ 15 % / ≤ 7 % · service tombé : immédiat · uplink perdu ≥ 1 min / ≥ 5 min.

### 2.5 Module E — Fonctions NAS (Phase 3)

| ID | Exigence (résumé) | Prio | Phase | Statut | Preuve | Date |
|---|---|---|---|---|---|---|
| FR-E01 | Explorateur web : navigation, création de dossier, renommage, déplacement, suppression | M | 3 | FAIT | PC/mock : test_nas.py API dossiers/move/corbeille et NasPanel ; recette docs/RECETTE_PHASE3.md ; matériel REPORTÉ | 2026-11-30 |
| FR-E02 | Upload (multi-fichiers, reprise) et téléchargement avec support `Range` | M | 3 | FAIT | PC/mock : test_nas_uploads.py reprise nouveau processus/crash/offset/fsync/Range et NasPanel.test.tsx ; recette Phase3 ; matériel REPORTÉ | 2026-11-30 |
| FR-E03 | Aperçus (images, PDF, texte, audio/vidéo en lecture directe) | S | 3 | FAIT | PC/mock : aperçu image/PDF/texte borné + média HTTP Range grant HttpOnly60s ; test_nas_media.py et UI ; codecs/navigateur matériel REPORTÉS | 2026-11-30 |
| FR-E04 | Corbeille avec restauration et purge automatique | M | 3 | FAIT | PC/mock : migration0018 identité persistante, tests panne/reconcile sans replay et purge ; legacy sans empreinte inspection manuelle ; recette Phase3 | 2026-11-30 |
| FR-E05 | Cloisonnement : racines autorisées, aucune traversée, quotas par utilisateur | M | 3 | FAIT | PC/mock : dir_fd/nofollow/nlink et quota agrégé toutes racines upload/restauration ; tests nas/uploads/backups/trash ; limites même UID documentées | 2026-11-30 |
| FR-E06 | Liens de partage temporaires (expiration, mot de passe optionnel, limite de téléchargements) | S | 3 | FAIT | PC/mock : test_nas_shares.py + NasSharesPanel.test.tsx, expiration/révocation/Argon2id/compteur durable ; docs/NAS_PHASE3.md | 2026-11-30 |
| FR-E07 | Serveur WebDAV intégré | S | 3 | FAIT | PC : vrai client webdav4/fsspec ls/open/read/seek + révocation ; HTTPX→ASGI sans socket, lecture seule bornée ; pas FUSE/Windows natif ; recette Phase3 | 2026-11-30 |
| FR-E08 | Partage SFTP ou SMB selon faisabilité | C | 3 | BLOQUÉ | Étude/diagnostic réalisés, service SFTP/SMB non implémenté : isolation UID et accord nouveau service/réseau ; option Could non abandonnée ; réserve acceptée à la clôture, PHO-6 | 2026-11-30 |
| FR-E09 | Sauvegardes planifiées (rsync ou restic), source locale ou distante vers le Pixel | S | 3 | FAIT | PC/mock : profils rsync locaux/cron UTC, occurrence durable sans replay ; test_nas_backups.py ; rsync réel CI47305500997 ; source distante non implémentée (alternative locale réalisée) | 2026-11-30 |
| FR-E10 | Rapport d'exécution des sauvegardes et vérification d'intégrité | S | 3 | FAIT | PC/mock : rapports durables/SHA-256/corruption/restauration exclusive+quota ; test_nas_backups.py dont J4 ; snapshots non chiffrés locaux ; matériel REPORTÉ | 2026-11-30 |
| FR-E11 | Détection de doublons par empreinte (hash) | C | 3 | FAIT | PC/mock : SHA-256 borné lecture seule et refus liens ; test_nas.py ; pas de suppression automatique ; docs/RECETTE_PHASE3.md | 2026-11-30 |
| FR-E12 | Gestion disque USB-OTG : détection, point de montage, espace | C | 3 | FAIT | PC/mock : sysfs USB positif/inconnu, timeout200ms, statvfs et mountpoint alias ; test_nas.py ; USB réel/permissions Termux REPORTÉS ; aucun montage automatique | 2026-11-30 |

### 2.6 Module F — Sécurité et administration

| ID | Exigence (résumé) | Prio | Phase | Statut | Preuve | Date |
|---|---|---|---|---|---|---|
| FR-F01 | Authentification identifiant + mot de passe (Argon2id) | M | 1 | FAIT | PC/mock : test_auth.py + Argon2id existant, tests login/TOTP ; aucun mot de passe par défaut ; matériel natif REPORTÉ | 2026-11-30 |
| FR-F02 | Authentification à deux facteurs (TOTP) | S | 4 | FAIT | PC/mock : test_totp.py/prepare + TotpLogin.test.tsx ; seeds locaux privés hors API, anti-rejeu durable0019, politique invalide sessions ; authenticator réel REPORTÉ | 2026-11-30 |
| FR-F03 | Rôles et permissions (admin, opérateur, lecteur), RBAC serveur | M | 1 | FAIT | PC/mock : test_auth.py/test_users.py et suites modules ; contrôles serveur admin/operator/reader ; sécurité des sessions propres accessible à tout rôle | 2026-11-30 |
| FR-F04 | Jetons d'accès courts + refresh révocable | M | 1 | FAIT | PC/mock : test_auth.py TTL1–15min et rejet exp-iat>900s, refresh rotatif/révocable ; test_sessions.py ; de563ca | 2026-11-30 |
| FR-F05 | Journal d'audit : qui, quoi, quand, IP, résultat | M | 1→2 | À FAIRE | Minimal en Phase 1, complet (exploitable, filtrable) en Phase 2 | |
| FR-F06 | Limitation de débit + blocage temporaire après échecs de connexion | M | 1 | FAIT | PC/mock : test_auth.py/test_totp.py admission+lockout IP/compte et absence blanchiment IP au succès ; mémoire bornée ; redémarrage réinitialise admission | 2026-11-30 |
| FR-F07 | Panneau « Exposition » : ports ouverts, services accessibles, tentatives échouées | S | 4 | À FAIRE | | |
| FR-F08 | Gestion des sessions actives et révocation | S | 4 | FAIT | PC/mock : test_sessions.py + SessionsPanel.test.tsx ; sessions propres/révocation auditée access+refresh ; catalogue100 ; flux ouverts non coupés instantanément | 2026-11-30 |
| FR-F09 | Sauvegarde chiffrée de la configuration et de la base + test de restauration | S | 4 | FAIT logiciel PC/CI | CLI Restic local,17 tests simulés + roundtrip Restic réel CI47347420892 ; Android REPORTÉ | docs/SAUVEGARDE_CHIFFREE.md |
| FR-F10 | Guide d'accès distant via WireGuard ou Tailscale (aucun port exposé) | S | 4 | PARTIEL | docs/ACCES_DISTANT_VPN.md réalisé ; aucun changement réseau, VPN réel non testé et REPORTÉ matériel | 2026-11-30 |

### 2.7 Module G — Intégration réseau MikroTik / hotspot (Phase 5)

| ID | Exigence (résumé) | Prio | Phase | Statut | Preuve | Date |
|---|---|---|---|---|---|---|
| FR-G01 | Connecteur MikroTik REST avec compte dédié à droits limités | C | 5 | À FAIRE | | |
| FR-G02 | État uplink, clients DHCP/Wi-Fi, entrées DNS statiques | C | 5 | À FAIRE | | |
| FR-G03 | Module hotspot : sessions actives, vouchers, abonnés, statistiques | C | 5 | À FAIRE | | |
| FR-G04 | Importer/relier l'application hotspot existante comme module optionnel | C | 5 | À FAIRE | | |

### 2.8 Module H — Paramètres et rapports

| ID | Exigence (résumé) | Prio | Phase | Statut | Preuve | Date |
|---|---|---|---|---|---|---|
| FR-H01 | Page de paramètres : intervalles, rétention, canaux, thème, langue (FR/EN) | M | 1→6 | À FAIRE | FR-H01 minimal en Phase 1, complet avec i18n en Phase 6 | |
| FR-H02 | Rapport hebdomadaire (résumé santé, incidents, tendances) en PDF ou e-mail | S | 5 | À FAIRE | | |
| FR-H03 | Export / import de la configuration | S | 2 | À FAIRE | | |
| FR-H04 | Page « À propos / diagnostic » : versions, dépendances, bouton « copier le diagnostic » | S | 2 | À FAIRE | | |

**Totaux** : 68 exigences — 32 **M** · 22 **S** · 14 **C**. À compter à chaque mise à jour du tableau de bord.

---

## 3. Checklist des exigences non fonctionnelles

| ID | Exigence (source) | Cible / KPI | Mesure | Statut |
|---|---|---|---|---|
| NFR-PERF-01 | RAM backend (§3.2) | < 150 Mo MVP · < 250 Mo V3 | À mesurer sur le Pixel | À FAIRE |
| NFR-PERF-02 | CPU moyen au repos (§3.2) | < 5 % MVP · < 8 % V3 | À mesurer sur le Pixel | À FAIRE |
| NFR-PERF-03 | Latence d'affichage du dashboard (§3.2) | < 1 s | À mesurer | À FAIRE |
| NFR-PERF-04 | Fraîcheur des métriques (§3.2) | ≤ 10 s MVP · ≤ 5 s V3 | À mesurer | À FAIRE |
| NFR-PERF-05 | Disponibilité API hors coupure électrique (§3.2) | ≥ 99 % MVP · ≥ 99,5 % V3 | Sur 7 jours (Phase 6) | À FAIRE |
| NFR-PERF-06 | Délai de détection d'un service tombé (§3.2) | ≤ 30 s MVP · ≤ 15 s V3 | Scénario RC-01 | À FAIRE |
| NFR-PERF-07 | Alertes envoyées sans faux positif répété (§3.2) | ≥ 90 % MVP · ≥ 95 % V3 | À observer | À FAIRE |
| NFR-PERF-08 | Couverture de tests backend (§3.2) | ≥ 70 % MVP · ≥ 80 % V3 | `pytest --cov` : **60 %** au squelette (2026-11-30) ; cible ≥ 70 % à J2 | EN COURS |
| NFR-PERF-09 | CPU collecteur à intervalle 10 s (§8.1) | ≤ 2 % en moyenne | À mesurer | À FAIRE |
| NFR-PERF-10 | Requêtes graphiques 30 jours (§8.1) | < 500 ms grâce aux agrégats | Test d'intégration | À FAIRE |
| NFR-PERF-11 | Taille du bundle front, page d'accueil (§8.1) | < 400 Ko compressés | `npm run build` : **77,78 Ko gzip** (squelette, 2026-11-30) | EN COURS |
| NFR-REL-01 | Redémarrage auto du backend en cas de crash (§8.2) | via runit | Test de kill du process | À FAIRE |
| NFR-REL-02 | Échec d'un capteur ne bloque pas la collecte (§8.2) | lecteur isolé, timeout, valeur `None` | Test unitaire par provider | À FAIRE |
| NFR-REL-03 | Métriques écrites par lots (§8.2) | Écriture groupée ~30 s, WAL | Revue de code + test | À FAIRE |
| NFR-SEC-01 | Aucune commande shell libre (§8.3, §14.3) | actions nommées en liste blanche uniquement | Revue + tests sécurité | À FAIRE |
| NFR-SEC-02 | Aucun secret dans logs / API / dépôt (§8.3) | 0 occurrence | `grep` + revue + `gitleaks` si dispo | À FAIRE |
| NFR-SEC-03 | TLS dès qu'on sort du réseau local (§8.3) | TLS actif, en-têtes HSTS/CSP… | Test en Phase 4 | À FAIRE |
| NFR-SEC-04 | Mots de passe en Argon2id (§14.2) | oui | Test unitaire | À FAIRE |
| NFR-SEC-05 | RBAC serveur sur chaque route (§14.2) | 403 si rôle insuffisant | Tests d'autorisation par route | À FAIRE |
| NFR-SEC-06 | Validation Pydantic systématique + ORM paramétré (§14.2) | oui | Revue + tests | À FAIRE |
| NFR-SEC-07 | Audit des dépendances (§14.2) | `pip-audit`, `npm audit` propres | CI hebdomadaire | À FAIRE |
| NFR-UX-01 | Responsive, utilisable à une main sur téléphone (§8.4) | oui | Test manuel DevTools + Pixel | À FAIRE |
| NFR-UX-02 | Thème sombre par défaut + thème clair disponible (§8.4) | oui | Test composant | À FAIRE |
| NFR-A11Y-01 | Contraste WCAG AA + navigation clavier (§8.4) | AA | `axe` / Lighthouse | À FAIRE |
| NFR-I18N-01 | Internationalisation FR et EN (§8.4, §10.2) | FR + EN | Test i18next | À FAIRE |
| NFR-MAINT-01 | Code typé : mypy sans erreur, TypeScript strict (§8.5) | 0 erreur | CI active (ruff+mypy strict backend, tsc strict frontend) ; périmètre complet à J2 | EN COURS |
| NFR-MAINT-02 | Documentation OpenAPI générée et à jour (§8.5) | `/openapi.json` cohérent | Test de contrat API | À FAIRE |
| NFR-MAINT-03 | Migrations Alembic pour tout changement de schéma (§8.5) | oui | Revue de `migrations/` | À FAIRE |
| NFR-MAINT-04 | Journalisation structurée JSON avec niveaux (§8.5) | oui | Revue de logs | À FAIRE |
| NFR-PORT-01 | Tourne aussi sur Linux classique (dev/tests) (§8.6) | providers `linux/` + simulés | CI sur Ubuntu | À FAIRE |
| NFR-OBS-01 | Endpoints `/health` et métriques internes (§8.7) | oui | Test `/health` | À FAIRE |
| NFR-OBS-02 | Journal d'erreurs consultable depuis l'interface (§8.7) | oui | Test E2E | À FAIRE |

---

## 4. Critères de sortie par phase (jalons J1–J6)

### Phase 0 — Cadrage et faisabilité (J1)
- [x] Dépôt initialisé selon l'arborescence §10.4 (`backend/`, `frontend/`, `deploy/`, `docs/`) — commits 49ba40e…d715885
- [x] `pyproject.toml`, `package.json`, pre-commit (ruff, prettier), CI (lint + tests + build front) en place et verts (preuve PC 2026-11-30)
- [x] `docs/FAISABILITE_TERMUX.md` rédigé + `deploy/termux/check-termux.sh` : vérifie python≥3.11, capteurs, Termux:API, install réelle des deps dans un venv jetable — **exécuté sur le Pixel le 2026-11-30** (rapport : `RAPPORT_J1_2026-11-30.md`, §4 réécrit avec les données réelles)
- [ ] Capteurs réels lus (thermique, batterie) : **illisibles sans root (R2 confirmé)** ; `/proc/meminfo` lisible ; Termux:API absente → alternative documentée (install Termux:API requise) ou « indisponible » propre — à trancher
- [x] Décision SQLite vs MariaDB consignée en ADR (ADR-02) sur preuve — **Validée** (module sqlite3 3.54.1 + aiosqlite importé sur le Pixel ; preuves PC)
- [ ] `argon2-cffi` validé sur le Pixel (ou repli `hashlib.scrypt` validé par le demandeur)
- [ ] Termux:API installée et `termux-battery-status` fonctionnel (ou R2 assumé et documenté)
- [ ] ADR-10 tranchée par le demandeur : adoption (déviation cahier, consignée en §9) **ou** Pydantic v2 conservée via alternative build (`pkg rust`/`maturin`, `pkg search pydantic`)
- [ ] **J1** : toutes les dépendances retenues installables sur le Pixel, ou alternative choisie et documentée

### Phase 1 — MVP Monitoring (J2)
- [x] Interface `MetricProvider` + providers `android/`, `linux/` et provider simulé pour les tests ; chaque lecteur isolé (timeout, `None` si indisponible)
- [x] Collecteur : tampon circulaire en mémoire, écriture par lots, agrégats 1 min / 1 h / 1 jour, rétention automatique (§9.5)
- [x] Auth : login, refresh, logout, `/auth/me`, rôles admin/opérateur/lecteur, limitation de débit
- [x] API : `/health`, `/system/overview`, `/system/stream` (SSE), `/system/metrics`, `/services` (+ `/system/processes`, `/system/battery`, `/system/storage`, `/system/network`, `/system/health-score` si S inclus)
- [x] Frontend : connexion, tableau de bord temps réel (cartes + mini-graphiques + score de santé), page Monitoring (1 h/24 h/7 j/30 j), thème sombre, responsive
- [x] Alerte : une règle de seuil + notification Telegram, avec anti-spam
- [ ] **REPORTÉ (accord demandeur)** — Déploiement sur le Pixel : services runit `phonenas-api`, `phonenas-collector`, `phonenas-scheduler` ; nginx (front statique + proxy `/api`)
- [ ] **REPORTÉ (accord demandeur)** — Consommation mesurée et comparée aux KPI (§3.2), consignée en section 12
- [ ] **J2 matériel REPORTÉ** : dashboard temps réel et alerte Telegram fonctionnels sur le Pixel

**Preuves pour les cases fonctionnelles ci-dessus** : recette PC/mock 2026-11-30, 48 tests backend + 10 tests frontend ; `docs/VALIDATION_PC_PIXEL_MOCK.md`. Les coches ne certifient ni matériel ni performances ni navigateur réel. Les providers partagent un code Linux/Termux plutôt que deux copies ; les S/C processus/SMART et finitions visuelles/accessibilité sont reportés en stabilisation, pas abandonnés. Collecteur intégré à l’API, pas de modules autonomes collector/scheduler.

### Phase 2 — Administration et optimisation (J3)
- [x] Actions de services start/stop/restart via liste blanche (rôle opérateur), auditées
- [x] Logs de services en direct (tail + SSE, filtre) ; ports en écoute rattachés aux services (FR-B06)
- [x] Auto-réparation avec compteur anti-boucle (FR-B05)
- [x] Nettoyage avec dry-run puis exécution (FR-C01) ; rotation/purge des logs (FR-C02) ; maintenance de la base (FR-C05)
- [x] Profils d'énergie Performance/Équilibré/Éco + throttling thermique (FR-C03, FR-C07)
- [x] Moteur de règles complet + règles « si… alors… » + canaux e-mail/ntfy/SMS + plages horaires de silence (FR-D02→D06)
- [x] Planificateur de tâches avec historique d'exécution + journal d'audit complet + mode maintenance (FR-C04, FR-C08, FR-F05)
- [x] **J3 PC/mock** : restart confirmé UI (ServicesPanel.test.tsx) + action API avec audit préalable/résultat (test_auth.py), simulation uniquement

**Portée des coches** : réalisation logicielle et tests PC/mock ; voir `docs/RECETTE_PHASE2.md` pour la matrice complète et les écarts. Les anciens états EN COURS sont conservés dans le journal.
- [ ] **REPORTÉ (accord demandeur)** — J3 sur Pixel/runit, builds natifs, transports réels, RAM/CPU et stabilité longue. Pas de validation réelle inventée.

### Phase 3 — NAS (J4)
Preuves logiciel PC/mock : `docs/RECETTE_PHASE3.md`. Aucun résultat physique déduit des coches.
- [x] Explorateur sécurisé PC/mock, racines/normalisation/refus liens/quota agrégé — tests NAS
- [x] Upload durable/reprise nouveau processus + Range et aperçus/média Range — tests uploads/media/UI
- [x] Corbeille/restauration/purge et inspection crash par identité — tests NAS/trash_recovery (legacy sans empreinte non adopté)
- [x] Partage temporaire et WebDAV lecture seule, client virtuel tiers réel — tests shares/dav_client
- [x] Sauvegardes locales rsync planifiées, rapports et SHA-256, restauration exclusive — tests backups ; fournisseur réel CI47305500997
- [x] Tests dédiés traversée/symlinks/hardlinks/quotas/revocation verts — suites NAS
- [x] **J4 PC/mock** : envoyé/partagé/sauvegardé/corbeille/restauré/téléchargé identique — test_j4_upload_share_backup_restore_download
- [x] Décision utilisateur : clôturer le logiciel avec réserve FR-E08 Could ; service SFTP/SMB toujours BLOQUÉ/non implémenté/non abandonné, suivi PHO-6 (coche = décision, pas réalisation E08)
- [ ] **J4 matériel/USB/Termux/performances/codecs réels : REPORTÉ** par accord jusqu'à recette matérielle finale
- [x] Clôture Phase3 **logiciel PC/mock avec réserve E08** explicitement acceptée ; J4 physique REPORTÉ ; aucun tag/release v0.3, déploiement ou merge main implicite

### Phase 4 — Sécurité et accès distant (J5)
- [x] 2FA TOTP et sessions **logiciel PC/mock** (FR-F02/F08) : tests totp/sessions/UI, migration0019 ; activation/authenticator réel non attestés
- [ ] Panneau « Exposition » : ports ouverts réels vs liste attendue, alerte sur écart (FR-F07)
- [x] Sauvegarde chiffrée de la configuration et de la base + test de restauration (FR-F09) — logiciel PC/CI47347420892, pas validation Android ni remplacement production
- [ ] En-têtes de sécurité (HSTS, CSP, X-Content-Type-Options, Referrer-Policy), CORS strict
- [x] Audit dépendances **PC/CI à date** : pip-audit0avis après correction outillage, npm0avis ; CI bloquante47341542785 verte. Environnement déployé à réauditer, pas garantie future
- [ ] Guide d'accès distant WireGuard/Tailscale (FR-F10) + test réel via VPN
- [ ] **J5** : liste de contrôle de durcissement (section 5) validée ligne par ligne

### Phase 5 — Intégration réseau
- [ ] Connecteur MikroTik REST avec compte dédié à droits minimaux (FR-G01) — aucune modification réseau sans accord explicite
- [ ] État uplink, clients DHCP/Wi-Fi, DNS statiques (FR-G02)
- [ ] Module hotspot optionnel : sessions, vouchers, abonnés, statistiques (FR-G03, FR-G04)
- [ ] Rapport hebdomadaire PDF/e-mail (FR-H02)
- [ ] Test de non-régression sur le hotspot existant (panel actuel toujours fonctionnel)

### Phase 6 — Stabilisation (J6)
- [ ] Tests terrain : 72 h puis 7 jours sur le Pixel (surchauffe simulée, coupure Wi-Fi, redémarrage)
- [ ] Scénarios de recette RC-01 → RC-08 tous verts (section 15)
- [ ] PWA peaufinée (installation, cache hors-ligne partiel) + i18n FR/EN complète
- [ ] Documentation finale : installation Termux pas à pas, exploitation, sécurité, contribution, API/OpenAPI
- [ ] **J6** : version 1.0, stabilité 7 jours sans intervention manuelle

---

## 5. Checklist sécurité et mise en production (§20.4 du cahier)

- [ ] Mots de passe administrateur forts et 2FA activée
- [ ] Aucun port ouvert vers Internet (vérifié depuis un réseau externe)
- [ ] Accès distant via VPN testé
- [ ] Sauvegarde chiffrée réalisée et restauration testée
- [ ] Alertes de test reçues sur chaque canal configuré
- [ ] Wake lock et exclusion d'optimisation batterie actifs
- [ ] Redémarrage complet du téléphone testé (Termux:Boot relance tout)
- [ ] Rétention et rotation des logs configurées
- [ ] Journal d'audit vérifié (entrées présentes pour chaque action sensible)
- [ ] Documentation d'exploitation remise

**Contrôles complémentaires internes**
- [ ] `.env` / `config.toml` hors dépôt, permissions `600`, modèle fourni sans valeurs (`.env.example`, `config.example.toml`)
- [ ] Aucun secret dans l'historique git (`git log -p | grep -iE 'token|secret|password'` contrôlé)
- [ ] Jetons courts (≤ 15 min) + refresh révocable et rotation à la déconnexion
- [ ] Limitation de débit sur `/auth/login` testée (blocage temporaire après N échecs)
- [ ] Traversée de chemin `../../etc` refusée et auditée (RC-04)
- [ ] Rôle lecteur refusé en 403 sur toute action d'écriture (RC-05)
- [ ] Upload : taille max, nom nettoyé, aucun fichier exécutable accepté
- [ ] En-têtes de sécurité présents sur les réponses (HSTS, CSP, …)
- [ ] CORS : liste d'origines autorisées stricte, pas de `*`
- [ ] Sauvegardes : dépendances hors téléphone + message clair « le téléphone n'est pas un stockage unique » (R9)

---

## 6. Journal d'exécution

| Date | Phase | Action | Preuve | Statut | Rollback |
|---|---|---|---|---|---|
| 2026-11-30 | 0 | Lecture intégrale du cahier des charges v1.0 et extraction des exigences (FR/NFR/KPI/RC/UC/risques) | `CAHIER_DES_CHARGES_PhoneNAS.md` | FAIT | n/a |
| 2026-11-30 | 0 | Création du fichier de pilotage `SUIVI_PROJET.md` (checklist complète du projet) | Ce fichier | FAIT | `git checkout 26c4a51 -- SUIVI_PROJET.md` (suppression) |
| 2026-11-30 | 0 | Commit + push de `SUIVI_PROJET.md` | commit 76f30ec, branche `arena/d03b1620-phonenas` | FAIT | `git revert 76f30ec` |
| 2026-11-30 | 0 | Scaffolding dépôt (gitignore, README, `.env.example`, `config.example.toml`) | commit 49ba40e | FAIT | revert commit |
| 2026-11-30 | 0 | Backend : pyproject + squelette (protocol MetricProvider, config, healthcheck, tests) — pytest **3 passed**, ruff/mypy strict OK, couverture 60 % | commit d55c9ca | FAIT (Linux) | revert commit |
| 2026-11-30 | 0 | Frontend : Vite + React 18 + TS strict, placeholder dashboard — build OK **77,78 Ko gzip**, vitest 1/1, eslint/tsc/prettier OK | commit 433eabc | FAIT (Linux) | revert commit |
| 2026-11-30 | 0 | CI GitHub Actions + `.pre-commit-config.yaml` | commit 3490c61 | FAIT | revert commit |
| 2026-11-30 | 0 | Outil faisabilité Termux (`check-termux.sh`, venv jetable) + install.sh + services runit + nginx exemple (port 8090) + `docs/FAISABILITE_TERMUX.md` | commit d715885 | PARTIEL (exécution Pixel manquante) | revert commit |

---

## 7. Compte rendu des modifications et améliorations

| Date | Type | Description | Motif | Impact | Fichiers touchés | Validé par |
|---|---|---|---|---|---|---|
| 2026-11-30 | amélioration | Création de `SUIVI_PROJET.md` avec la totalité des exigences du cahier pré-remplies à `À FAIRE`, plus UC, RC et contrôles complémentaires | Demande explicite (« génère un fichier de checklist le long du projet ») | Pilotage centralisé dès le Jour 0 ; aucune dérive silencieuse possible | `SUIVI_PROJET.md` | demandeur |
| 2026-11-30 | correctif | `uvicorn` retenu **sans** `[standard]` (uvloop/Cython évités sur Termux ; SSE n'en a pas besoin) | Réduction du risque R1 | Déploiement plus sûr sur le téléphone | `backend/pyproject.toml` | agent (ADR-08) |
| 2026-11-30 | amélioration | `slowapi` non retenu ; limitation de débit via middleware maison en Phase 1 (cahier §10.1 « ou middleware maison ») | Moins de dépendances sur le téléphone | 1 dépendance de moins à valider | `backend/pyproject.toml`, `docs/FAISABILITE_TERMUX.md` | agent (ADR-09) |
| 2026-11-30 | correctif | Hatchling : suppression de `readme` pointant hors projet (`../README.md`) — build éditable impossible | Erreur `prepare_metadata_for_build_editable` | Installation backend possible | `backend/pyproject.toml` | agent |
| 2026-11-30 | correctif | Front : `@types/uplot` supprimé (inexistant sur npm ; uplot embarque ses types) ; `eslint-plugin-react-hooks` ^5 (compat. ESLint 9) ; `defineConfig` depuis `vitest/config` | Erreurs d'install/lint rencontrées | Build front vert | `frontend/package.json`, `frontend/vite.config.ts` | agent |
| 2026-11-30 | amélioration | nginx exemple sur port **8090** (8081 déjà pris par l'app hotspot — ne pas y toucher) ; bloc `/api/` sans bufferisation pour SSE | Éviter tout conflit avec le service en production (cahier §2.1) | Zéro risque pour le hotspot | `deploy/nginx/phonenas.conf` | agent |
| 2026-11-30 | correctif | Historique `origin/main` squashé (commit unique, sans base commune) ; branche re-pointée sur `916619c` puis `merge -s ours origin/main` (2110819) | Le sandbox a été re-cloné cette session ; perte du premier-parent linéaire | PR vers `main` de nouveau possible ; historique des preuves conservé | `.git` (aucun fichier applicatif touché) | agent |
| 2026-11-30 | amélioration | Import des preuves téléphone dans le dépôt : `RAPPORT_J1_2026-11-30.md` + `docs/FAISABILITE_TERMUX.md` §4 réécrite (données réelles) ; §6 alternatives chiffrées ; §5 ADR-02 validée | J1 exécuté hors branche par le demandeur | Documentation alignée sur le réel ; J1 reste à fermer | `RAPPORT_J1_2026-11-30.md`, `docs/FAISABILITE_TERMUX.md` | agent |
| 2026-11-30 | modif | ADR-10 (FastAPI 0.99.1 + Pydantic v1, suppression de pydantic-settings) constatée **appliquée sur la lignée `main` uniquement** ; **non adoptée sur cette branche** | Stack imposée Pydantic v2 (cahier §10.1) ; alternative fastapi 0.115.x/pydantic v1 documentée ; build Rust `pkg rust` à retester | Aucun fichier applicatif modifié sur cette branche | `backend/pyproject.toml` (main uniquement, non appliqué ici) | **en attente validation demandeur** |

---

## 8. Décisions (ADR)

| ID | Date | Décision | Alternatives écartées | Raison | Statut |
|---|---|---|---|---|---|
| ADR-01 | 2026-11-30 | FastAPI plutôt que Django ou Flask | Django, Flask | Asynchrone, typé, OpenAPI natif, léger (cahier §9.6) | Validée |
| ADR-02 | 2026-11-30 | SQLite (WAL) par défaut, MariaDB/PostgreSQL optionnels | MariaDB, PostgreSQL | Zéro service supplémentaire, moins de RAM ; SQLAlchemy permet de changer (cahier §9.6). Preuves PC + Pixel 2026-11-30 (module sqlite3 3.54.1 ; aiosqlite importé) | **Validée** |
| ADR-03 | 2026-11-30 | SSE avant WebSocket | WebSocket | Plus simple, suffisant pour du flux descendant, reprise auto navigateur (cahier §9.6) | Validée |
| ADR-04 | 2026-11-30 | Front compilé hors du téléphone | Node sur Termux | Évite d'installer Node et d'encombrer le téléphone (cahier §9.6) | Validée |
| ADR-05 | 2026-11-30 | Actions en liste blanche uniquement | Shell libre | Réduit drastiquement le risque d'exécution arbitraire (cahier §9.6, §14.3) | Validée |
| ADR-06 | 2026-11-30 | Pas de dépendance au root | Root Android | Large compatibilité, risque réduit (cahier §9.6) | Validée |
| ADR-07 | 2026-11-30 | Couche provider abstraite (android/linux/simulé) | Lecture directe dans le code métier | Développement et tests sur PC, déploiement sur téléphone (cahier §9.6) | Validée |
| ADR-08 | 2026-11-30 | `uvicorn` sans extra `[standard]` (pas de uvloop) | `uvicorn[standard]` | SSE n'a pas besoin de uvloop ; évite une lib Cython/Rust compilée sur Termux (R1) | Validée (à confirmer sur Pixel) |
| ADR-09 | 2026-11-30 | Pas de `slowapi` : middleware maison de limitation de débit (Phase 1) | slowapi | Une dépendance de moins ; cahier §10.1 autorise explicitement le middleware maison | Validée |
| ADR-10 | 2026-11-30 | FastAPI 0.99.1 + Pydantic 1.10.27 ; suppression `pydantic-settings` ; config `Settings` → `dataclass` | Pydantic v2 + build Rust sur device ; fastapi 0.115.x + pydantic v1 ; Termux `pkg` précompilé | `pydantic-core` : aucun wheel `android` (vérifié, 140 fichiers, 2.0.0→2.50.5) ; rustup refuse `aarch64-unknown-linux-android` ; fastapi 0.165 impose `pydantic>=2.9`. Appliquée sur la lignée `main` (import/ Linux vérifié : 6 tests verts) | **NON APPLIQUÉE sur cette branche** — déviation majeure au cahier §10.1 ; validation explicite du demandeur requise (FAISABILITE §4.2, §6) |
| ADR-11 | 2026-11-30 | fastapi 0.115.x + pydantic v1 (accepte `pydantic>=1.7.4,<3`, vérifié PyPI) comme repli intermédiaire | fastapi 0.99.1 (ADR-10) | FastAPI bien plus récent que 0.99 avec la même contrainte Pydantic v1 ; jamais fastapi ≥ 0.165 sans Pydantic v2 | Proposée — non testée (à valider sur le Pixel) |

---

## 9. Écarts au cahier des charges

| Date | Exigence | Écart (modifiée / reportée / abandonnée) | Justification | Validation requise | Statut |
|---|---|---|---|---|---|
| 2026-11-30 | Stack imposée §10.1 (Pydantic v2, FastAPI récent) | Modifiée (lignée `main`, ADR-10) — non adoptée sur cette branche | `pydantic-core` sans wheel Android ; maturin/rustup refusent la cible ; FastAPI ≥ 0.165 exige Pydantic v2 | **OUI** — déviation de la stack imposée par le cahier | En attente décision demandeur |
| 2026-11-30 | §8.3 / §14.2 « Mots de passe en Argon2id » | Reportée (bloquée) | `argon2-cffi-bindings` : aucun wheel `android` (0/41 fichiers) ; build interrompu ~10 min sur le Pixel ; `pkg install argon2` existe côté système | Oui — si repli `hashlib.scrypt` (stdlib, mémoire-dur) proposé | En attente décision demandeur |

> Règle : toute déviation du cahier est inscrite ici avec motif et validation du demandeur. Le cahier reste figé ; les changements passent par cette section, pas par une réécriture silencieuse.

---

## 10. Risques et problèmes

| ID | Risque / problème | Prob. | Impact | Mitigation prévue | Statut |
|---|---|---|---|---|---|
| R1 | Dépendance Python impossible ou très lente à installer sur Termux | **Confirmé** | Élevé | Pixel 2026-11-30 : `pydantic-core` non installable (aucun wheel Android ; rustup refuse la cible) ; `argon2-cffi` non validé. Alternatives : (a) `pkg search pydantic`/`python-pydantic`, (b) `pkg install rust` (triple `aarch64-linux-android` natif, contrairement à rustup) + maturin, (c) ADR-10 (fastapi 0.99 + pydantic v1, appliquée sur `main`), (d) fastapi 0.115.x + pydantic v1 | **Ouvert — décision demandeur requise** |
| R2 | Capteurs inaccessibles selon la version d'Android | **Confirmé** | Moyen | Pixel 2026-11-30 : `/sys/class/thermal` et `/sys/class/power_supply` illisibles ; `/proc/{stat,loadavg,uptime,net/dev}` refusés ; `/proc/meminfo` lisible ; `uptime(1)` OK ; Termux:API absente → providers sur meminfo + uptime + Termux:API, sinon « indisponible » (cahier §8.2) | Ouvert — mitigation à implémenter en Phase 1 |
| R3 | Android tue les services en arrière-plan | Élevée | Élevé | `termux-wake-lock`, exclusion optimisation batterie, Termux:Boot, chien de garde | Ouvert |
| R4 | Surchauffe ou gonflement de la batterie (charge permanente) | Moy. | Élevé | Alertes température, throttling, reco limite de charge 80 %, surveillance santé batterie | Ouvert |
| R5 | Usure du stockage flash par écritures fréquentes | Moy. | Moyen | Écriture par lots, agrégats, rétention automatique, logs limités | Ouvert |
| R6 | L'outil de supervision consomme trop (RAM/CPU) | Moy. | Moyen | Budgets de ressources, profil Éco, mesure continue vs KPI | Ouvert |
| R7 | Faille de sécurité (commande arbitraire, traversée de chemin) | Faible | Critique | Liste blanche, tests dédiés, revue, `pip-audit`/`npm audit` | Ouvert |
| R8 | Exposition accidentelle sur Internet | Faible | Critique | Panneau « Exposition », VPN obligatoire, aucune redirection de port sur la box | Ouvert |
| R9 | Perte de données NAS (téléphone défaillant) | Moy. | Élevé | Sauvegardes hors téléphone, avertissement clair : pas un stockage unique | Ouvert |
| R10 | Dépassement de planning | Moy. | Moyen | Priorisation MoSCoW, MVP court, livraisons incrémentales par phase | Ouvert |
| R11 | Perte de session ou du routeur lors des tests réseau | Faible | Moyen | Rollback prêt avant toute modif, compte routeur dédié à droits minimaux | Ouvert |
| R12 | Historique `main` squashé sans base commune (dépôt re-créé depuis un autre poste) — perte de traçabilité des commits atomiques | Réalisé | Moyen | Réconcilié côté branche (`merge -s ours`, 2110819) ; **règle : tout passe par cette branche + PR, jamais de push direct sur `main`** | Mitigé — vigilance |
| R13 | Termux:API absente (`termux-battery-status`, SMS) | Réalisé | Moyen | `pkg install termux-api` + app Termux:API + permissions ; sinon capteurs batterie/SMS indisponibles (FR-A04, FR-D02 partiellement) | Ouvert |

---

## 11. Dette technique et idées d'amélioration

| ID | Description | Priorité | Phase cible |
|---|---|---|---|
| DT-01 | Documenter l'installation complète d'un zéro-état (téléphone vierge → panneau opérationnel) | Haute | 6 |
| DT-02 | Intégration continue : exécution automatique des tests sur push (GitHub Actions), obligatoire dès le 1er commit de code | Haute | 0 |
| DT-03 | ~~pre-commit mypy local~~ laissé à la CI (stubs lourds) | Basse | 0 |
| DT-04 | Stratégie canonique branche ↔ `main` après re-clone : confirmer que `main` accepte le merge-ours (2110819) ou décider d’un rebuild propre de `main` | Haute | 0 |
| DT-05 | Retester le build Pydantic v2 sur le Pixel avec `pkg install rust` (le triple est natif, contrairement à rustup) avant de valider ADR-10 | Haute | 0 |
| ID-01 | Multi-appareils : superviser plusieurs téléphones/mini-serveurs (agents + concentrateur) | C | V4 |
| ID-02 | Application Android compagnon (notifications natives, contrôle de la charge) | C | futur |
| ID-03 | Prise connectée pour limiter la charge à 80 % automatiquement (domotique) | C | futur |
| ID-04 | Moteur de prévision avancé (batterie, stockage, charge) | C | futur |
| ID-05 | Système de plugins chargés dynamiquement | C | futur |
| ID-06 | Gestion de médias (galerie photos, lecteur musique/vidéo, indexation) | C | futur |
| ID-07 | Export Prometheus/Grafana pour utilisateurs avancés | C | futur |
| ID-08 | Multi-utilisateurs avancé : espaces privés, quotas fins | C | V4 |

---

## 12. Métriques mesurées

| Date | RAM backend | CPU repos | Latence dashboard | Fraîcheur métriques | Couverture tests | Remarque |
|---|---|---|---|---|---|---|
| 2026-11-30 | n/m (non déployé) | n/m | n/m | n/m | 60 % (squelette) | Backend Linux : 3 tests verts (Phase 0) ; front 77,78 Ko gzip. KPI cibles en section 3. |
| 2026-11-30 | n/m | n/m | n/m | n/m | 100 % (6 passed, venv ADR-10) | Venv `origin/main` (fastapi 0.99.1 + pydantic 1.10.27) : 6 tests verts, ruff/mypy OK. Pixel : Python 3.14.10, pip 26.3, nginx 1.31.10, module sqlite3 3.54.1. |

---

## 13. Rapports de session

### Session 2026-11-30 — Phase 0 (cadrage)
- **Date / durée / phase** : 2026-11-30 · initialisation · Phase 0
- **Réalisé** : lecture complète du cahier v1.0 ; création de `SUIVI_PROJET.md` avec les 68 exigences FR, les NFR/KPI, les checklists par phase avec jalons J1–J6, la grille de mise en production, les 11 risques, les ADR du cahier. Aucune ligne cochée sans preuve.
- **Modifications et améliorations** : création du fichier de suivi (voir section 7). Aucun écart au cahier.
- **Tests** : aucun code applicatif à ce stade ; structure prête pour `pytest` / Vitest / Playwright en Phase 1.
- **Métriques** : non mesurables à ce stade.
- **Problèmes / risques** : R1 à R11 repris du cahier, tous Ouverts ; à réévaluer à chaque jalon.
- **Décisions à valider** : aucune. ADR-02 (SQLite WAL) reste « à confirmer en Phase 0 » avec preuve d'installation.
- **Prochaines actions** :
  1. Initialiser le dépôt (arborescence §10.4) + `pyproject.toml` / `package.json` + pre-commit + CI.
  2. Écrire `docs/FAISABILITE_TERMUX.md` (script de vérification des dépendances et des capteurs sur le Pixel).
  3. Valider chaque dépendance Python sur le téléphone (ou documenter l'alternative) et consigner ADR-02.
  4. Lancer la Phase 1 (providers + collecteur) une fois J1 coché.

### Session 2026-11-30 (fin de journée) — Phase 0 ~50 %
- **Date / durée / phase** : 2026-11-30 · Phase 0 (cadrage) — exécution PC
- **Réalisé** : scaffolding complet commité sur `arena/d03b1620-phonenas` :
  - dépôt selon §10.4 (commits 49ba40e, d55c9ca, 433eabc, 3490c61, d715885) ;
  - backend FastAPI minimal (`/api/v1/health`), protocole `MetricProvider`, config Pydantic, **pytest 3/3, ruff + mypy strict : 0 erreur**, couverture 60 % ;
  - frontend Vite/React/TS strict (placeholder dashboard, i18n FR/EN) : **build 77,78 Ko gzip**, vitest 1/1, eslint/tsc/prettier OK ;
  - CI GitHub Actions (backend lint/types/test + frontend lint/test/build, pip-audit informatif) + pre-commit ;
  - `check-termux.sh` : vérifie les capteurs (`/sys/class/thermal`, `/sys/class/power_supply`, `/proc/*`), `termux-battery-status`, `sv`, et installe les 13 deps dans un venv jetable sur le Pixel ; syntaxe vérifiée, exécuté hors Termux (échecs attendus, informatif).
- **Modifications et améliorations** : uvicorn sans `[standard]` ; slowapi écarté ; nginx exemple en 8090 ; correctifs packaging (hatchling) et npm (deps) — voir section 7.
- **Tests** : backend 3 passed / frontend 1 passed / aucun test téléphone encore.
- **Métriques** : bundle 77,78 Ko gzip (budget 400 Ko) ; RAM/CPU non mesurables (pas déployé).
- **Problèmes / risques** : R1 en cours de levée — `pydantic-core` et `argon2-cffi-bindings` sont les points critiques Android ; compilation possible mais lente. Phase 1 non démarrée (J1 non coché).
- **Décisions à valider** :
  1. ADR-02 SQLite WAL — confirmation après exécution de `check-termux.sh` sur le Pixel.
  2. Port nginx 8090 pour PhoneNAS (évite 8081, inchangé).
  3. OK pour ouvrir une PR vers `main` depuis `arena/d03b1620-phonenas` une fois J1 coché ?
- **Prochaines actions** :
  1. **Vous** : dans Termux, lancer `bash deploy/termux/check-termux.sh` (sortie complète à me transmettre).
  2. Reporter les résultats dans `docs/FAISABILITE_TERMUX.md` §4 ; confirmer ADR-02 ; cocher J1.
  3. Démarrer la Phase 1 (providers android/linux, collecteur, auth, dashboard) sur `arena/d03b1620-phonenas`.

---

### Session 2026-11-30 (après-midi) — Revue du travail J1 exécuté hors branche
- **Date / durée / phase** : 2026-11-30 · Phase 0 (cadrage) — revue post-exécution Pixel
- **Réalisé** :
  - Lecture de `RAPPORT_J1_2026-11-30.md` (transmis par le demandeur) ; le travail y décrit : push d’un dépôt recréé sur `main` (squash `4ebc599`, sans base commune avec cette branche), ADR-10 appliquée sur `main` uniquement (fastapi 0.99.1 + pydantic 1.10.27), `docs/FAISABILITE_TERMUX.md` §4 remplie avec les données réelles du Pixel, J1 déclaré PARTIEL.
  - **Vérification croisée côté PC** : venv sur copie exacte de l’arbre `origin/main` → `pytest` **6 passed**, `ruff check` OK, `ruff format --check` OK, `mypy --strict` OK (fastapi 0.99.1 / pydantic 1.10.27). La lignée `main` fonctionne telle que livrée.
  - **Vérification PyPI** : aucun wheel `android` pour `pydantic-core` (2.0.0 → 2.50.5, 140 fichiers inspectés) ni pour `argon2-cffi-bindings` (41 fichiers) ; `fastapi ≥ 0.165` exige `pydantic>=2.9` ; `fastapi ≤ 0.115` accepte `pydantic>=1.7.4,<3`. Les faits du rapport sont exacts ; ADR-10's prefix « 0.100+ impose Pydantic v2 » est toutefois imprécis (fastapi 0.115.x reste compatible pydantic v1) — voir ADR-11.
  - **Réconciliation des historiques** : le sandbox a été re-cloné cette session (HEAD 26c4a51) puis re-pointé sur `916619c` (disque vérifié **byte-identique** à `origin/arena/d03b1620-phonenas` avant le reset) ; `merge -s ours origin/main` (commit **2110819**) — l’arbre canonique de cette branche reste conforme au cahier ; le squash `4ebc599` devient ancêtre, une PR vers `main` est de nouveau possible. Aucun fichier applicatif modifié par le merge.
  - Import de `RAPPORT_J1_2026-11-30.md` dans le dépôt ; `docs/FAISABILITE_TERMUX.md` §4 réécrite avec les données réelles (Python 3.14.10, uid u0_a190, thermal/power_supply illisibles, `/proc/meminfo` OK, Termux:API absente, sqlite3 module 3.54.1, nginx 1.31.10, rsync/restic absents) ; §5 ADR-02 **Validée** ; §6 alternatives chiffrées (pkg python-pydantic, `pkg rust` + maturin natif, fastapi 0.115.x + pydantic v1, repli scrypt) ; §7 J1 : resté décoché.
- **Modifications et améliorations** : historique Git réconcilié ; import des preuves J1 ; ADR-10 explicitement **non adoptée sur cette branche** (stack imposée Pydantic v2, §10.1) — voir sections 7, 8, 9.
- **Tests** : PC — squelette 3 passed (Linux) ; vérification croisée ADR-10 : 6 passed ; front inchangé (1 passed, build 77,78 Ko gzip). Téléphone — aucun test automatisé exécuté à ce jour (seulement le script de faisabilité).
- **Métriques** : aucune nouvelle mesure déployée (Phase 1 non démarrée). Couverture : 60 % (squelette). Venv ADR-10 : 6 passed.
- **Problèmes / risques** : R1 confirmé (pydantic-core non installable sur le Pixel) ; R2 confirmé (capteurs illisibles) ; R12 (historique squashé — mitigé, commit 2110819) ; R13 (Termux:API absente) ; `argon2-cffi` non validé (build interrompu ~10 min).
- **Décisions à valider par le demandeur** :
  1. **ADR-10** : l’adopter (déviation §10.1 actée) **ou** rester sur Pydantic v2 via build on-device (`pkg install rust`, maturin) / paquet `pkg search pydantic` — sachant que fastapi 0.115.x + pydantic v1 est un repli intermédiaire plus sain que fastapi 0.99.1.
  2. **argon2-cffi** : reprendre le build avec toolchain Termux complète, **ou** repli `hashlib.scrypt` (stdlib, RFC 7914) — écart au §8.3/§14.2 « Argon2id », validation requise.
  3. **Stratégie Git** : confirmer que `main` accepte le merge `ours` 2110819 (recommandé) **ou** demander un rebuild propre de `main` depuis cette branche (force-push à votre main).
  4. **Termux:API** : confirmer l’installation (`pkg install termux-api` + app + permissions) pour batterie/SMS/wake-lock.
  5. **Process** : ne plus pousser sur `main` en direct — tout passe par cette branche + PR.
- **Prochaines actions** :
  1. Le demandeur tranche ADR-10 (+ argon2, + stratégie Git, + Termux:API).
  2. Rejouer `check-termux.sh` → bilan sans FAIL bloquant → cocher J1.
  3. Démarrer la Phase 1 (providers android/linux + collecteur).

### Session 2026-11-30 (soir) — Option A appliquée, test SSH négatif
- **Date / durée / phase** : 2026-11-30 · Phase 0 — clôture de la remise en état de l'historique
- **Réalisé** : push **fast-forward** `4ebc599 → d705fb3` (Option A validée par le demandeur) — aucun commit réécrit, le squash `4ebc599` reste ancêtre ; `main` inchangé. Revérification complète locale : backend 3 passed, ruff/mypy strict OK ; frontend vitest 1/1, build 77,78 Ko gzip, lint/tsc/prettier OK. Test SSH depuis le sandbox : **timeout** — le diag doit être exécuté sur le Pixel par le demandeur.
- **Modifications et améliorations** : aucune applicative ; `SUIVI_PROJET.md` à jour (journal + action suivante).
- **Décisions demandeur** : A (push restauration) ✅ ; règle retenue : **tout passe par cette branche + PR ; zéro push direct sur `main`**.
- **Décisions encore attendues** : ADR-10 (Pydantic v2 build vs fastapi 0.115.x + pydantic v1 vs ADR-10 actuelle) ; argon2-cffi (build vs repli scrypt) ; Termux:API (installer ?).
- **Prochaines actions** :
  1. Exécuter les commandes de diag sur le Pixel et transmettre les sorties (§6 `docs/FAISABILITE_TERMUX.md`).
  2. Trancher ADR-10 (+ argon2, + Termux:API).
  3. Rejouer `check-termux.sh` sans FAIL bloquant → cocher J1 → démarrer la Phase 1.

## 14. Cas d'usage (§5.2 du cahier)

| ID | Cas d'usage | Acteur | Phase | Statut |
|---|---|---|---|---|
| UC-01 | Consulter l'état global du téléphone en un coup d'œil | Tous | 1 | À FAIRE |
| UC-02 | Recevoir une alerte quand la température dépasse 45 °C | Admin | 1→2 | À FAIRE |
| UC-03 | Redémarrer un service en échec depuis le navigateur | Admin, Opérateur | 2 | À FAIRE |
| UC-04 | Basculer en profil « Éco » pendant une coupure d'électricité | Admin | 2 | À FAIRE |
| UC-05 | Parcourir et télécharger des fichiers stockés sur le téléphone | Admin, Lecteur | 3 | À FAIRE |
| UC-06 | Partager un fichier via un lien expirant dans 24 h | Admin | 3 | À FAIRE |
| UC-07 | Sauvegarder automatiquement un dossier vers le Pixel | Admin | 3 | À FAIRE |
| UC-08 | Analyser l'évolution de la batterie sur 30 jours | Admin | 1→3 | À FAIRE |
| UC-09 | Nettoyer caches et logs lorsque l'espace est faible | Admin, Opérateur | 2 | À FAIRE |
| UC-10 | Voir les clients connectés au routeur MikroTik | Admin | 5 | À FAIRE |
| UC-11 | Consulter le journal d'audit des actions sensibles | Admin | 2 | À FAIRE |

---

## 15. Scénarios de recette (§16 du cahier)

| ID | Scénario | Résultat attendu | Phase | Statut | Preuve |
|---|---|---|---|---|---|
| RC-01 | Arrêt volontaire d'un service | Détection ≤ 30 s, alerte envoyée, redémarrage auto si activé | 2 | À FAIRE | |
| RC-02 | Température simulée au-dessus du seuil | Alerte + throttling des tâches lourdes | 2 | À FAIRE | |
| RC-03 | Disque rempli à 90 % | Alerte + proposition de nettoyage | 2 | À FAIRE | |
| RC-04 | Tentative de lecture `../../etc` via l'API fichiers | Refus + entrée d'audit | 3 | À FAIRE | |
| RC-05 | Rôle lecteur tentant un redémarrage de service | Refus 403 | 2 | À FAIRE | |
| RC-06 | Coupure du Wi-Fi 5 min | Reprise propre, aucune perte de service | 6 | À FAIRE | |
| RC-07 | Redémarrage du téléphone | Retour automatique de tous les services | 6 | À FAIRE | |
| RC-08 | Restauration d'une sauvegarde sur une installation vierge | Application fonctionnelle et données retrouvées | 4 | À FAIRE | |

---

## 16. Points de vigilance permanents (à relire à chaque session)

1. Aucun secret dans le code, les logs, les réponses d'API, les commits.
2. Aucune commande shell libre exposée ; liste blanche uniquement.
3. Jamais de modification sur le hotspot existant, le MikroTik ou les règles réseau sans accord explicite du demandeur.
4. Un changement risqué à la fois, avec preuve avant/après et rollback prêt.
5. Chaque dépendance ajoutée doit être vérifiée comme installable sur Termux.
6. Écritures disque limitées (lots, rétention) pour préserver la flash.
7. Ne cocher une ligne de ce fichier que si la preuve existe.
8. Ne jamais pousser sur `main` en direct : tout passe par cette branche + PR vers `main` (R12).
9. Stack imposée Pydantic v2 : toute déviation (ADR-10) doit être explicitement validée par le demandeur et consignée en section 9 avant d’être codée ici.

### Session 2026-11-30 — Démarrage du développement autorisé
- Décision explicite demandeur : commencer l’application, tests téléphone à la fin. Critères Pixel de J1 REPORTÉS (pas validés), exception à la séquence de validation documentée ; phases 2–6 non démarrées.
- EN COURS : premier lot Phase 1, providers lecture seule CPU/RAM/disque/uptime et isolation du collecteur (FR-A01/A02/A05/A08). Aucun endpoint sensible public ajouté.
- Pydantic v2 et Argon2id conservés ; aucune installation sur téléphone, exposition réseau ou nouveau service permanent.
- Environnement restauré sans suppression : fichiers locaux vérifiés identiques au remote puis index/historique réalignés sur f0c802d ; branche inchangée.

#### Bilan du premier lot — 2026-11-30
- Phase 1 EN COURS ; durée non chronométrée. Providers RAM, CPU différentiel global/par cœur, stockage du volume configuré, uptime implémentés. FR-A01/A02/A05/A08 PARTIELS : fréquences CPU, volumes multiples, charge et intégration API/UI restent à faire.
- Collecteur : snapshots horodatés UTC, collecte concurrente, timeouts isolés, annulation propagée, tampon borné et sérialisation des échantillonnages. Pas de persistance, agrégation ni boucle périodique à ce stade.
- Preuves PC : `cd backend && .venv/bin/ruff check app tests` OK ; `ruff format` appliqué ; `mypy` strict OK (8 fichiers) ; `pytest --cov=app --cov-fail-under=70` **10 passed**, couverture **91,85 %**. Tests de sources absentes/malformées, CPU différentiel, stockage, timeout, erreur, annulation, tampon borné.
- Aucun changement frontend ni nouveau package. Aucun endpoint de monitoring non authentifié ajouté. RAM/CPU cibles et compatibilité Pixel NON mesurés.
- Risques : threads fichiers non interrompus par timeout (limités aux fichiers locaux), permissions Android inchangées. Aucun critère J1/J2 coché sans preuve.
- Prochaines actions (ordre) : (1) migrations ORM ; (2) auth Argon2id, jetons révocables, RBAC, limitation et audit ; (3) persistance/agrégats/collecte périodique ; (4) API protégée et interface ; (5) services/alertes et tests Pixel en fin de développement.

### Session 2026-11-30 — Suite Phase 1
- EN COURS : socle ORM/migration initiale, comptes et sessions, authentification sécurisée et API protégée (FR-F01/F02/F03/F05). J1 Pixel toujours REPORTÉ ; J2 non acquis. Phases 2–6 non démarrées.
- Changement sensible : schéma initial Alembic, uniquement sur base neuve ; sauvegarde requise avant migration d’une base existante. Retour arrière : arrêter le backend et restaurer la sauvegarde ; aucune migration destructive automatique au démarrage.

#### Bilan — socle applicatif Phase 1 (2026-11-30)
- Durée non chronométrée. Implémenté : ORM utilisateurs/sessions/audit/snapshots, migration Alembic 0001, bootstrap local masqué sans compte par défaut ; auth Argon2id, JWT courts, refresh cookie rotatif haché, révocation serveur, garde admin, verrouillage compte/IP après échecs, audit minimal. FR-F01/F02/F03/F05 restent PARTIELS, pas de gestion des comptes/UI admin complète.
- Implémenté : collecte périodique 5 s, écriture transactionnelle par lots 30 s et purge brute 24 h, API overview/history/CSV/SSE protégée. Interface connexion/cartes/historique CPU/CSV et rafraîchissement polling 5 s. FR-A11/A12 PARTIELS : SSE serveur présent, client polling, agrégats/zoom et rétention longue absents.
- Preuves PC : 15 tests backend passent, couverture 84,52 % ; ruff check/format et mypy strict (12 fichiers) OK ; migration réelle SQLite temporaire `alembic upgrade head` puis `alembic check` : aucun écart ORM. Frontend : build TS strict OK (78,58 Ko JS gzip), ESLint OK, Vitest 1/1 (test squelette seulement).
- Aucun package supplémentaire, aucune manipulation du téléphone, aucun déploiement permanent. Documentation : `docs/DEVELOPPEMENT_PHASE1.md` décrit lancement et limites. J2 NON coché, Phase 1 PARTIELLE.
- Écarts au cahier : §11.1 snapshot JSON temporaire au lieu de métriques normalisées ; §9.5 agrégats/rétention longue absents ; §9.4 interface encore polling. À corriger avant clôture, sans abandon des exigences M.
- Risques ouverts : limiteur mémoire mono-worker/redémarrage, concurrence d’auth à durcir, validation Pixel et dépendances natives reportées, audit minimal, absence d’indicateur de panne de persistance. Aucun secret dans le dépôt ; secret de production requis, secret dev éphémère.
- Prochaines actions : (1) normalisation métriques/agrégats ; (2) providers manquants/services et Telegram ; (3) SSE/refresh côté UI et tests métier ; (4) durcissement auth/audit et tests sécurité ; (5) validation E2E/performance/Pixel finale.

### Session 2026-11-30 — Validation PC et Pixel simulé demandée
- EN COURS : providers Android et services en lecture seule, fixtures Pixel, tests de dégradation, rapport reproductible de validation PC/mock.
- Accord demandeur pour validation par simulation ; ne vaut pas preuve sur matériel. Aucune case de compatibilité native, performance Pixel ou fonctionnement réseau réel ne sera cochée sur cette base. Périmètre courant Phase 1 ; phases suivantes non démarrées.

#### Bilan — validation PC/Pixel mock (2026-11-30)
- Durée non chronométrée. FAIT sur PC : providers batterie Termux:API, thermique sysfs, état runit en lecture seule (liste blanche configurable, aucun service configuré par défaut), fixtures Pixel synthétiques et tests dégradés. FR-A03/A04/B01 PARTIELS, pas de preuve matérielle ni PID/durée runit.
- FAIT sur PC/mock : seuil température et Telegram HTTP avec cooldown 900 s même en panne, secret via environnement uniquement ; livraison Telegram réelle NON TESTÉE. FR-D01 PARTIEL (pas de gestion de règles persistante).
- Interface raccordée au SSE avec header Bearer et renouvellement sur 401 ; parseur testé sur fragments/commentaires/CRLF/JSON invalide. FR-A11 PARTIEL (pas de navigateur E2E). Argon2id explicite 19 MiB/2 passes/parallélisme 1, vérifications simultanées bornées à 2 ; KPI Pixel non mesurés.
- Preuve reproductible : `python3 scripts/validate.py` exécuté avec succès, **28 tests backend, 87,52 % couverture**, ruff lint/format, mypy strict OK ; migration temporaire + Alembic check OK ; frontend **4 tests**, lint/TS/format/build OK, JS 78,89 Ko gzip. CI : seuil de couverture 70 % rendu bloquant.
- Documents : `docs/VALIDATION_PC_PIXEL_MOCK.md` (preuves et limites), `docs/INSTALLATION_TERMUX.md` (recette ultérieure et retour arrière). Unités collector/scheduler historiques non fonctionnelles : README corrigé, ne pas activer ; collecte intégrée à l’API mono-worker.
- Écarts §9.4 : client SSE implémenté (remplace le polling du lot précédent). Écarts §9.5/§11.1 toujours ouverts. Aucune mesure réelle Android, aucune réception Telegram réelle. J1/J2 non cochés, application non déclarée terminée, phases 2–6 non démarrées.
- Prochaines actions : normalisation/agrégats ; réseau/historique complet ; détection services ; gestion comptes/audit et tests E2E ; recette performance/matériel finale.

### Session 2026-11-30 — Exécution autorisée sans compatibilité matérielle
- EN COURS : fin du stockage Phase 1 (FR-A12), schéma normalisé, agrégats 1 min/1 h/1 j, rétention et historique 30 j. Compatibilité Android explicitement REPORTÉE par le demandeur ; tests PC/mock maintenus. Aucun critère matériel considéré validé.
- Migration additive 0002, sans suppression de données ni downgrade destructif. Préparer une sauvegarde avant utilisation sur base existante ; restauration de sauvegarde comme rollback. Aucune migration appliquée à une base du téléphone.
- Lot métriques vérifié : `python3 scripts/validate.py` OK — 32 tests backend, couverture 89,34 %, 4 tests front, lint/format/typing/build OK, migration 0002 et Alembic check OK. Un écart FLOAT/Double détecté par Alembic a été corrigé par types Float explicites ; contrôle relancé vert.
- Implémenté : brut normalisé, agrégats minute/heure/jour avec avg/min/max/count et idempotence des agrégats sur retries ; rétention 24 h/14 j/365 j/illimitée ; historique 7 j/30 j et CSV accessibles. Snapshots JSON historiques conservés pour compatibilité des vues 24 h ; pas de backfill d’agrégats anciens. Débits monotones /proc/net/dev et fréquences sysfs ajoutés (latence/Wi-Fi restent indisponibles, pas de ping arbitraire).
- EN COURS : gestion des comptes administrateur (FR-F01/F03/F05), RBAC serveur, désactivation et révocation des sessions, interface dédiée ; protection contre auto-suppression des droits admin. Audit cible ajouté par migration additive 0003. Mono-worker maintenu ; aucun utilisateur réel modifié.

#### Bilan — gestion des comptes et validation complète PC (2026-11-30)
- Phase 1 EN COURS, durée non chronométrée. API admin de création/liste/mise à jour des comptes ; rôles limités par schéma Pydantic ; désactivation, changement de rôle ou mot de passe révoquent les sessions ; auto-désactivation/rétrogradation admin refusée. Revalidation des droits sous verrou mono-worker. Pas de suppression de compte.
- Interface comptes intégrée au dashboard admin : création, choix du rôle, activation/désactivation avec confirmation ; lecteur/opérateur n’accèdent pas à la liste API (403). Tests composant sur fetch mock ; pas d’E2E navigateur. API reset mot de passe présente, UI reset et pagination au-delà de 100 comptes restent à ajouter.
- Migration additive 0003 : cible audit structurée, aucun secret/hachage exposé dans les réponses. Limite : exclusivité des mutations conçue pour un worker ; pas de support multi-instance revendiqué.
- Preuve finale : `python3 scripts/validate.py` réussie — **34 tests backend, couverture 86,68 %**, **6 tests frontend**, ruff lint/format, mypy strict (17 fichiers), TS, build et migrations 0001→0003/Alembic check OK. JS 79,92 Ko gzip, CSS 2,27 Ko gzip. Compatibilité matérielle non testée conformément à la demande.
- Checklist par FR synchronisée avec les preuves ; correction de traçabilité : les jetons correspondent à FR-F04, le limiteur à FR-F06 ; FR-F02 est le TOTP de Phase 4, toujours À FAIRE.
- Phase 1 non clôturée : zoom/historique complet, charge moyenne, latence/Wi-Fi, PID/durée services et détection de chute, audit IP/filtrage, tests sécurité/E2E/reprise. Phases 2–6 non commencées ; aucune fausse validation globale.
- Prochaines actions : (1) services et détection de chute ; (2) terminer monitoring/zoom ; (3) durcir audit/auth et recette E2E PC ; (4) clôture Phase 1 hors critères matériels reportés ; (5) Phase 2 en ordre.

### Session 2026-11-30 — Suite supervision puis administration
- EN COURS Phase 1 : états runit avec PID/durée, détection des transitions et événements persistants, endpoints services et vues d’alerte ; zoom historique, métriques manquantes et audit. Compatibilité Pixel toujours REPORTÉE ; pas de commande d’administration réelle exécutée.
- Migration additive 0004 pour les événements de services et IP d’audit. Sauvegarde avant migration sur base existante, restauration de sauvegarde comme rollback. Phase 2 non démarrée tant que le socle Phase 1 n’est pas clôturé/différé explicitement.

#### Passage Phase 1 → Phase 2 — périmètre PC/mock (2026-11-30)
- Recette PC/mock du socle Phase 1 réussie : `python3 scripts/validate.py` (39 tests backend, 88,36 %, 8 tests front ; migration 0004, Alembic check, lint/format/typing/build OK). Scénario UI jsdom login→SSE→historique→services down→logout ; tests API réels ASGI/SQLite, pas de navigateur ni Pixel réel.
- Implémenté depuis le lot précédent : services avec PID/durée, transitions up/down persistantes et dédupliquées (None n’est pas down), route `/services` et événements, bannière dashboard, graphique multi-métriques avec zoom temporel clavier/réinitialisation, audit admin filtré/paginé avec IP de connexion, charge moyenne/MemFree, volumes supplémentaires configurables, Wi-Fi via proc et sonde TCP optionnelle (désactivée par défaut), score de santé explicable, seuil température avec durée continue et remise à zéro si mesure absente.
- Critères fonctionnels Phase 1 validés PC/mock ; critères **déploiement/compatibilité et KPI Pixel/J2 matériel REPORTÉS** conformément à l’accord demandeur. J2 réel reste non coché. Processus/SMART (S/C), polissage responsive/accessibilité et vraie recette navigateur reportés à la stabilisation Phase 6, non abandonnés. Gestion complète des règles d’alerte et auto-réparation relèvent de Phase 2.
- ADR : collecteur intégré au lifespan de l’API mono-worker (option tâche de fond prévue §9.2), pas de lancement des anciens placeholders collector/scheduler. Une panne de persistance prolongée peut perdre les plus anciens échantillons bornés ; suivi opérationnel à durcir en Phase 6. Pas d’affirmation de production-ready.
- EN COURS Phase 2 : actions services nommées et en liste blanche distincte de la supervision ; désactivées par défaut, RBAC opérateur/admin, audit préalable obligatoire et résultat, délai maximum et budget anti-boucle. Aucun appel réel sv depuis les tests de mutations.

#### Bilan Phase 2 — premier lot services (2026-11-30)
- Durée non chronométrée. FAIT PC/mock : commandes start/stop/restart nommées, flag off par défaut + liste gérable distincte, lecteur refusé, relecture du rôle actif, audit demandé avant effet et résultat après, confirmation d’état, deadline, conflit et budget 3 tentatives/600 s (mémoire + audit durable). Boutons opérateur/admin avec confirmation ; aucune commande sv réelle exécutée.
- Durcissement auth : admission login réservée avant tout await, file bornée et budgets par compte/IP ; succès compte ne supprime plus les échecs IP. Limite connue : mono-worker et limiteur login mémoire, à durcir sans prétendre à la production.
- Preuve finale : `python3 scripts/validate.py` **48 tests backend, 89,11 %**, **10 tests frontend**, ruff/mypy/TS/lint/format/build OK, migration 0004/Alembic check OK. Bundle JS 81,90 Ko gzip. Tests pré-audit indisponible = zéro appel runner, annulation, conflit, mappings et budget conservé après recréation du moteur.
- Documentation `docs/ADMINISTRATION_SERVICES.md` et rapports actualisés ; `.env.example` reste sans secrets, mutations off, listes vides. Aucun nouveau package ou service permanent. Matériel et mesures restent REPORTÉS.
- Risques : mono-instance, crash après effet peut laisser intention sans résultat, audit résultat en panne ne peut annuler sv. Auto-réparation, logs, nettoyage, profils, planificateur et moteur règles Phase 2 non implémentés. Phases 3–6 non démarrées.
- Prochaines actions : (1) logs sécurisés ; (2) nettoyage dry-run validé et maintenance ; (3) profils/planificateur ; (4) règles/notifications/anti-boucle auto ; (5) recette Phase 2 PC/mock avant NAS.

### Session 2026-11-30 — Poursuite demandée Phases 2 à 4
- EN COURS : Phase 2, nettoyage avec aperçu/confirmation et racines dédiées, logs autorisés, profils d’énergie. Phases 3/4 à traiter après critères Phase 2, pas de clôture automatique ni d’abandon d’exigences M.
- Changement sensible : opérations fichiers destructives uniquement derrière flag désactivé par défaut, racines configurées explicitement et jeton d’aperçu ; aucune suppression hors répertoires temporaires de tests. Retour arrière : flag off ; les fichiers supprimés ne sont pas restaurables (limite affichée, pas d’exécution réelle).
- Lot nettoyage/logs vérifié : 58 tests backend passent, ruff/mypy OK. Aperçus bornés, jetons liés au compte/expirants/usage unique, audit préalable ; tests de remplacement fichier/racine, symlinks/hardlinks et replay. Logs JSON à champs autorisés uniquement, tail borné 64 Kio/200 entrées ; logs bruts non exposés (FR-B03 reste PARTIEL, limite documentée).
- EN COURS : migration additive 0005 profils, réglages uniquement internes à PhoneNAS (pas de fréquence CPU Android ni de service tiers), intégration à la cadence de collecte et garde thermique des tâches lourdes.
- Profils PC vérifiés (59 tests backend) : cadence 5/10/30 s personnalisable, pause lourde et seuil thermique ; aucun réglage CPU Android. Migration 0005 additive, active/cache après commit. EN COURS : planificateur intégré, désactivé par défaut, actions fermées purge métriques/profils, cron UTC, historique et audit.

#### Bilan — maintenance Phase 2 (2026-11-30)
- Durée non chronométrée. Implémenté : cleanup aperçu/confirmation/capacité 120 s/usage unique, audit préalable, racines dédiées FD/O_NOFOLLOW, comparaison inode/taille/mtime, limites de volume ; suppression off par défaut. Seuls fichiers temporaires de tests supprimés, jamais téléphone ni données du dépôt.
- Implémenté : logs tail JSON à champs fermés, filtre et SSE bornés, UI ; aucune source par défaut, aucun message brut transmis. Limite explicite FR-B03 : pas encore un lecteur universel sûr de logs tiers ; rotation automatique absente (FR-C02).
- Profils performance/balanced/eco personnalisables, stockage migration 0005 et cache après commit, cadence interne (5–60 s), pause lourde et seuil thermique. Garde au lancement cleanup/purge ; température absente = aucune garantie, pas zéro. Aucun réglage CPU Android ni réseau.
- Planification migration 0006 : cron UTC, catalogue fermé purge/profils, définitions admin créées off, flag global off, compte propriétaire revérifié, pré-audit/historique, limite 1 exécution/tâche/minute, erreurs sans secrets, boucle intégrée (pas de daemon). UI opérateur/admin, pause/désactivation et historique. Limites : mono-instance, occurrences pouvant être perdues après crash, pas exactly-once, autres actions à intégrer.
- Sécurité : erreurs 422 ne réémettent ni input ni champ inconnu, erreurs ORM 503 sans SQL/paramètres ; repr settings/credentials secrets masqués. Tests lecture/gestion selon rôles, aucune 2FA ou fonctionnalité Phase 4 prétendue par ces correctifs.
- Preuve finale : `python3 scripts/validate.py` **68 tests backend, 89,26 %**, **13 tests frontend**, ruff lint/format (47 fichiers), mypy strict (25 fichiers), TS/ESLint/Prettier/build OK ; migrations 0001→0006 et Alembic check OK sur DB temporaire. Lifespan collecteur/scheduler et flush de sortie testés sans tâche orpheline. JS 84,62 Ko gzip / CSS 2,45 Ko gzip.
- Documentation : `docs/MAINTENANCE_PHASE2.md`, validation/installation/suivi et modèles d’environnement mis à jour. Pas de dépendance ajoutée (APScheduler existant, frontière import non typée isolée). Aucun service permanent supplémentaire ni accès Pixel.
- Écarts au cahier : FR-C01 sous-ensemble plat .tmp/.cache/.log, FR-B03 structured-only ; pas d’abandon de ces M, restent PARTIELS. Rotation/rétention logs, auto-réparation, VACUUM/ANALYZE, règles complètes/canaux complémentaires et mode maintenance avec sauvegarde non implémentés. Phases 3/4 non ouvertes pour respecter l’ordre ; demande 2→4 reste en cours, pas déclarée satisfaite.
- Risques/rollback : suppression définitive (pas de rollback fichiers), processus même UID non isolé contre toute course POSIX, montages distants non supportés, purge DB irréversible sans sauvegarde. Effets et audit final non atomiques. Retour sécurité : flags off et aucune racine/source configurée ; schéma via restauration sauvegarde pré-migration uniquement.
- Prochaines actions (max 5) : rotation/rétention et logs complets sûrs ; règles/notifications et auto-réparation ; maintenance DB/mode maintenance ; recette de sortie Phase 2 PC/mock ; NAS Phase 3 puis sécurité Phase 4.

- Durcissements finaux testés dans cette validation : fingerprint cleanup inclut ctime_ns (mtime restaurée ne masque pas une modification), et revalidation de next_run pour ne pas exécuter une tâche automatique reportée après sélection.

### Session 2026-11-30 — Moteur de règles et notifications Phase 2
- EN COURS : règles persistantes à opérateurs fermés, durée/cooldown/silence UTC, épisodes ouverts/acquittés/résolus et outbox Telegram/ntfy. Notifications réelles off par défaut ; tests exclusivement transports mockés. Migration additive 0007, sauvegarde avant application sur base existante, rollback par restauration. Phases 3/4 toujours non ouvertes.
- Environnement reconstitué : fichiers comparés octet par octet au remote 8a42f77 avant réalignement non destructif de l’index/historique sur cette même branche ; aucun fichier remplacé.

#### Bilan de lot — 2026-11-30, règles et outbox
- Durée non chronométrée. Phase 2 EN COURS ; demande Phases 2→4 non terminée. Aucun critère matériel passé artificiellement et aucune intervention réseau/téléphone.
- Implémenté/testé PC/mock : règles à six opérateurs, durée continue, reset inconnu/trou, transaction commune métriques/épisodes/outbox, cooldown durable, silence UTC, sévérité, acquittement/résolution ; droits revérifiés, règles off par défaut, 32 règles maximum. Migration 0007 additive.
- Telegram/ntfy : transports mockés uniquement, flag global off par défaut, destinations en environnement, timeout/absence de redirections, logs HTTP neutralisés pour les secrets, intention durable avant réseau, issue crash inconnue sans replay automatique, file bornée. Ancien envoi température direct supprimé ; créer explicitement une règle (compatibilité documentée).
- Preuve finale : `python3 scripts/validate.py` réussi — **91 tests backend, 88,13 %**, **13 tests frontend**, Ruff lint/format 51 fichiers, mypy strict 27 modules, TS/ESLint/Prettier/build ; migrations 0001→0007 et `alembic check` sans dérive sur DB temporaire. Frontend inchangé, JS 84,62 Ko gzip/CSS 2,45 Ko. Première tentative arrêtée faute de node_modules, puis npm ci et reprise intégrale réussies ; aucune dépendance ajoutée.
- Fichiers principaux : app/alert_rules.py, app/notifications.py, core/database.py/config.py, monitoring.py/main.py, migration 0007, tests/test_alert_rules.py/conftest.py/test_lifecycle.py, .env.example et docs/MAINTENANCE_PHASE2.md.
- Statuts : FR-D01/D03 API implémentées/testées mais produit PARTIEL faute d'UI ; FR-D02 PARTIEL (Telegram/ntfy mockés, e-mail/SMS absents) ; FR-D04 PARTIEL (cooldown/déduplication, pas d'hystérésis/regroupement) ; FR-D06 PARTIEL (silence UTC même critiques, exception critique absente) ; FR-D07 PARTIEL (API paginée sans écran/filtres complets), FR-D08 À FAIRE. Aucun Must abandonné.
- Risques : mono-worker, acquittement après réservation pouvant arriver trop tard pour empêcher l'envoi, pas exactly-once, cooldown dès mise en file, historique sans rétention automatique, résultats d'envoi dans outbox et pas tous dans audit. Aucune mesure réelle RAM/CPU Android ou compilation Termux. Retour sécurité flag off ; restauration sauvegarde pour rollback schéma. Secrets de tests fictifs seulement.
- Prochaines actions (max 5) : compléter règles/UI/canaux/anti-spam ; rétention/rotation/maintenance DB ; auto-réparation et recette sortie Phase 2 ; NAS Phase 3 ; sécurité Phase 4. Les critères non implémentés restent ouverts, pas confondus avec les essais matériels REPORTÉS.

### Session 2026-11-30 — Demande terminer Phase 2 puis Phase 3
- EN COURS : poursuite des critères Phase 2 sans clôture de convenance : hystérésis configurable et interface règles/historique. Phase 3 à ouvrir après recette des critères Phase 2, matériel toujours REPORTÉ. Index local reconstitué après comparaison intégrale des fichiers avec le dernier commit distant, sans remplacement de fichiers.
- EN COURS : canaux e-mail/SMS manquants FR-D02, implémentation stdlib SMTP TLS et commande Termux nommée, destinations uniquement en environnement, sans nouveau service/dépendance et sans envoi réel. Un SMS peut être facturé : l'activation reste explicite côté serveur et règle.
- EN COURS : FR-C02, logs applicatifs dédiés gérés par PhoneNAS avec rotation bornée et rétention configurable, off sans répertoire explicitement configuré. Ne renomme/supprime jamais les logs tiers configurés pour le tail. Tests seulement dans dossiers temporaires privés. FR-C05 : action nommée database.optimize intégrée au scheduler et à l'UI, PRAGMA littéral via SQLAlchemy, garde thermique/audit/historique.

#### Bilan de session — 2026-11-30, poursuite de finalisation Phase 2
- Durée non chronométrée. Demande « terminer Phase 2 puis Phase 3 » EN COURS, pas satisfaite dans son ensemble. Aucune clôture fictive : Phase 2 EN COURS, Phase 3 À FAIRE. Les limitations fonctionnelles ne sont pas reclassées en essais matériels REPORTÉS.
- Implémenté : UI règles admin création/édition/activation confirmée, historique filtré état/sévérité paginé, acquittement/résolution opérateur avec confirmation ; hystérésis migration additive 0008 (défaut 0, eq/ne exclus) ; regroupement par canal des 8 intentions d'un tick, cooldown et déduplication conservés ; exception critique au silence UTC.
- Implémenté : adaptateurs e-mail SMTP TLS implicite stdlib et SMS commande nommée Termux sans shell, destinations environnement uniquement, validation et erreurs sanitisées. Flags/règles off par défaut, aucun message réel. SMTP dans thread : annulation ne rappelle pas un envoi ; issue inconnue sans replay, risque documenté. Aucun nouveau paquet ni service permanent.
- Implémenté : rotation/rétention logs propres, dossier dédié privé opt-in (vide par défaut), fichiers 0600, O_NOFOLLOW, limites taille/nombre/âge et scan borné, format à champs fermés ignorant totalement messages/args/tracebacks, action cron logs.rotate. Ne touche pas aux logs tiers ; purge irréversible des seules archives gérées, tests uniquement temporaires. Pas de garantie contre un autre processus malveillant du même UID.
- Implémenté : action cron database.optimize (PRAGMA optimize fixe via SQLAlchemy, exception technique aux CRUD ORM pour maintenance moteur), garde thermique/compte/budget/pré-audit/historique ; purge métriques existante conservée. Pas de VACUUM ou changement moteur, aucune intervention production.
- Preuve finale : `python3 scripts/validate.py` réussi : **110 tests backend, 88,67 %**, **17 tests frontend**, Ruff lint/format (57 fichiers), mypy strict (30 modules), TS/ESLint/Prettier/build ; migration temporaire 0001→0008 et Alembic check sans dérive. JS **86,44 Ko gzip**, CSS **2,45 Ko gzip**. Échecs intermédiaires corrigés : assertion UI de chaîne vide asynchrone, ordre d'import test. État final validé intégralement.
- Fichiers : modules alert_rules/notifications/notification_channels/managed_logs/database_maintenance, config/ORM/migration0008, monitoring/scheduler/service_logs ; AlertsPanel/Dashboard/MaintenancePanel ; tests alertes/canaux/logs/scheduler/UI ; .env.example et docs/MAINTENANCE_PHASE2.md. Dépendances PC recréées dans les répertoires ignorés, lock npm inchangé.
- Statuts mis à jour, sans effacer les précédents lots : FR-D01/D03/D07 FAIT PC/mock ; FR-D02 adaptateurs quatre canaux FAIT mock, livraison réelle REPORTÉE ; FR-D04/06 FAIT PC/mock (regroupement limité au tick, pas de fenêtre étendue) ; FR-C05 FAIT SQLite PC, matériel REPORTÉ ; FR-C02 FAIT pour journaux applicatifs propres, intégration logs tiers PARTIELLE. FR-B03, FR-C01 et FR-C03 restent PARTIELS (messages tiers sûrs, nettoyage général, workers/services actifs). FR-B05/C08/D05/D08 toujours À FAIRE. Aucun Must abandonné.
- Sécurité/rollback : toutes nouveautés d'effets externes off/non configurées ; aucune racine active ni port exposé, aucun accès Pixel. Revenir aux flags off/retirer le dossier logs ; suppression d'archives non restaurable ; schéma rollback par restauration de sauvegarde pré-migration. Auth/RBAC inchangés. Budget RAM/CPU réel non mesuré, pas de performance Android prétendue.
- Prochaines actions (max 5) : compléter FR-C03 et nettoyage FR-C01 ; compléter logs FR-B03 ; auto-réparation/mode maintenance et règles actionnables/test UI ; recette de sortie Phase 2 ; puis démarrer NAS Phase 3. Demande Phase 3 non oubliée, pas ouverte prématurément.

### Session 2026-11-30 — Poursuite FR-C01/FR-C03
- EN COURS avant code : nettoyage récursif borné, sélection selon type de racine configuré côté serveur (cache/temp tous fichiers réguliers éligibles ; logs noms fermés), empreinte des parents et refus des liens/montages. Aperçu obligatoire/usage unique/audit conservés, flag off. Puis workers de collecte bornés et profils de services autorisés. Phase 3 reste À FAIRE jusqu'à recette Phase 2.
- Index local reconstruit uniquement après comparaison octet par octet avec origin/arena/d03b1620-phonenas (71a62c6) : aucun fichier remplacé.
- EN COURS FR-C03 : workers = concurrence des providers (pas processus Uvicorn, toujours mono-worker), 1–8 ; états souhaités de services nommés dans la liste blanche. Application volontairement en deux temps : activation profil interne puis aperçu/application d'un service à la fois, avec version + état attendu, confirmation et moteur d'actions existant. Aucun arrêt/redémarrage implicite au démarrage ou via cron de profil ; rollback explicite via panneau services, effet unique réversible à chaque confirmation.

#### Bilan de lot — 2026-11-30, nettoyage et profils
- Durée non chronométrée. Phase 2 EN COURS ; Phase 3 À FAIRE. Implémentation effective de FR-C01/FR-C03 étendue, pas de modification du périmètre restant ni de validation matérielle inventée.
- FR-C01 FAIT PC pour racines dédiées : récursivité opt-in depuis l'aperçu, types serveur selective/cache/temporary/logs, noms de fichiers quelconques autorisés uniquement dans racines cache/temp explicitement jetables. Bornes 8 niveaux/256 dossiers/5000 entrées/1000 fichiers/128 Mio ; FD O_NOFOLLOW, contrôle propriétaire, refus autres devices, empreintes parents+fichiers. Prévalidation globale puis par fichier, jeton 120 s après scan/usage unique/compte lié, changement chemin/type refusé, audit et garde thermique conservés. Aucun rmdir ni suppression réelle hors tests temporaires. Montages bind/distants et adversaire même UID non confinés, limites documentées.
- FR-C03 FAIT PC/mock : migration additive 0009 workers/services/version, concurrence providers 1–8 via sémaphore appliquée au cycle suivant, presets perf8/balanced4/eco1 ; service_states up/down uniquement liste blanche. UI édition workers/services, aperçu du profil actif et confirmation d'une seule mutation à la fois ; flags off par défaut, acteur/version/état revérifiés jusque sous verrou du moteur d'actions, audit préalable et budget 3/10 min partagés. Pas de mutation services implicite par activation/cron/startup. Retour arrière explicite par panneau services, soumis au budget ; pas de garantie de compensation immédiate. Aucune commande sv réelle exécutée.
- Preuve finale : `python3 scripts/validate.py` réussi, **125 tests backend, 88,67 %**, **19 tests frontend** ; Ruff lint/format (58 fichiers), mypy strict (30 modules), TS strict/ESLint/Prettier/build. Alembic upgrade 0001→0009 et check sans dérive sur base temporaire. JS **87,20 Ko gzip**, CSS **2,45 Ko gzip**. Tests supplémentaires : politiques récursives/renommage parent/symlink/permissions/type changé/liens/profondeur/volume/nombre ; profil sans effet implicite/whitelist révoquée/version obsolète/état concurrent/rollback mock ; plafond de concurrence ; UI confirmation et invalidation des aperçus.
- Fichiers : cleanup.py, core/config.py/database.py, power.py, providers/collector.py, monitoring.py, service_actions.py, migration0009, tests/test_cleanup.py/test_power.py, MaintenancePanel et tests frontend, .env.example et docs/MAINTENANCE_PHASE2.md. Aucune dépendance ni service permanent ajouté, aucune configuration production/réseau modifiée.
- Risques/rollback : suppression de fichiers définitive uniquement si activée et confirmée ; aucun rollback de fichier, backup opérateur préalable. Cache/temp mal configuré peut sélectionner des données utiles : exemple environnement vide et avertissement explicite. Same-UID races résiduelles, pas de support montages distants/bind. Rétablir flags off et politique précédente pour désactiver les effets ; migration par restauration de sauvegarde pré-upgrade. Android/Termux natif, RAM/CPU et effets réels REPORTÉS.
- Écarts restants : FR-B03 toujours PARTIEL (texte libre tiers non exposé sans schéma sûr) ; FR-B05/C08/D05/D08 À FAIRE. Aucun Must abandonné, aucun élément non codé présenté comme matériel seulement. Documentation historique conservée et complétée avec état actualisé.
- Prochaines actions (max 5) : logs tiers à schéma explicite ; auto-réparation bornée ; mode maintenance/sauvegarde ; règles actionnables/test notification UI et recette Phase 2 ; démarrage Phase 3 NAS ensuite.

### Session 2026-11-30 — Auto-réparation FR-B05
- EN COURS : politiques de redémarrage de services nommés, durée d'arrêt continu, données fraîches, propriétaire admin actif, double opt-in global/politique et flag actions existant. Compteur durable partagé ServiceActions (3 mutations/10 min), verrou commun, état revérifié avant commande, audit préalable ; aucune commande réelle. Intégration à la boucle existante sans nouveau service. Phase 2 EN COURS, Phase 3 À FAIRE.
- Index local rétabli après comparaison intégrale des fichiers à 8116710 sur cette branche ; aucun fichier remplacé.

#### Bilan de lot — 2026-11-30, auto-réparation FR-B05
- Durée non chronométrée. Phase 2 EN COURS, Phase 3 À FAIRE. FR-B05 FAIT PC/mock : politiques persistantes de redémarrage pour services dans managed ET supervised, off par défaut (global/politique/actions), durée continue 10–3600 s ; propriétaire admin actif revérifié avant commande, limite huit politiques.
- Arrêt ignoré si snapshot inconnu/périmé/futur/pré-activation/rejoué ; trous de collecte et état up/unknown réinitialisent la durée. Après redémarrage confirmé up, nouvelle panne = nouvelle durée. Profil actif demandant down (ou plusieurs actifs incohérents) suspend la réparation. Politique/version/propriétaire/profil revérifiés dans le moteur commun sous verrou service ; pas de garantie atomique entre dernière lecture DB et commande système.
- Compteur ServiceActions durable partagé (3 mutations/service/10 min, échecs compris), résiste au remplacement/redémarrage du moteur ; budget refusé = backoff conservateur 600 s. Intention et consommation du snapshot commités avant effet ; annulation issue unknown sans replay du sample. Sorties et erreurs brutes non exposées. Audit demandé/résultat de réparation ET commandes existantes ; rétention audits encore ouverte.
- Intégration à la boucle scheduler existante, flag indépendant du cron, aucune tâche/daemon/dépendance supplémentaire. UI admin édition/confirmation d'activation/désactivation/suppression versionnée d'une politique déjà off ; lecteur/opérateur consultation seule. Suppression d'une ancienne politique hors catalogue libère un emplacement et conserve l'audit, sans toucher le service. Inconnu affiché comme indisponible, pas désactivé par défaut d'information.
- Preuve finale : `python3 scripts/validate.py` réussi, **140 tests backend, 87,97 %**, **24 tests frontend** ; Ruff lint/format **61 fichiers**, mypy strict **31 modules**, TS strict/ESLint/Prettier/build. Migration temporaire 0001→0010 et Alembic check sans dérive. JS **88,25 Ko gzip**, CSS **2,48 Ko gzip**. Tests ajoutés : flags/durée/unknown/gap/future/stale/replay/récupération, budget après remplacement moteur, révocation compte/rôle/listes/politique, profil down, annulation/audit impossible sans commande, limite huit et suppression confirmée, lecture collecteur, UI droits/confirmation/indisponibilité. Échecs intermédiaires Ruff/imports et narrowing mypy corrigés avant cette validation complète.
- Fichiers principaux : app/auto_repair.py, core/database.py/config.py, scheduler/main/service_actions, migration0010, fixture/test_auto_repair, AutoRepairPanel/Dashboard/tests, .env.example, docs/MAINTENANCE_PHASE2.md. Aucun sv réel exécuté, aucune suppression de fichier/téléphone/réseau/production ; runners simulés et base temporaire uniquement.
- Risques/rollback : un redémarrage peut interrompre les requêtes du service et ne restaure pas sa mémoire ; désactiver stoppe seulement les tentatives futures. Un arrêt manuel peut être réparé si politique active : la désactiver avant arrêt volontaire ou utiliser un profil down. Mono-worker, pas exactly-once ; budget actions commun peut retarder une intervention manuelle. Aucun KPI Android CPU/RAM ni capteur/commande réelle validé (REPORTÉS). Retour sécurité global false/politique off ; schéma par restauration de sauvegarde pré-upgrade.
- Écarts : FR-B03 PARTIEL, FR-C08/D05/D08 À FAIRE ; pas de clôture Phase 2 ni abandon de Must. Le mode maintenance devra également suspendre les tentatives automatiques lors de son implémentation.
- Prochaines actions (max 5) : schémas sûrs logs tiers FR-B03 ; mode maintenance avec sauvegarde FR-C08 ; règles actionnables FR-D05 ; test d'envoi UI FR-D08 et recette sortie Phase 2 ; NAS Phase 3 ensuite.
- Publication : code FR-B05 commité/poussé `5a9fe65` sur arena/d03b1620-phonenas ; PR brouillon **#1** vers main : https://github.com/Kevtreh/PhoneNAS/pull/1. Pas de fusion ; la PR reste brouillon tant que les critères ouverts sont présents. main non modifiée.

### Session 2026-11-30 — Mode maintenance FR-C08
- EN COURS : état durable versionné, bannière et blocage des nouvelles opérations lourdes/auto-réparation ; sauvegarde SQLite cohérente et privée, opt-in par répertoire serveur, aucun redémarrage automatique. Pas de dépendance/service nouveau ; tests sur base temporaire. Une copie privée non chiffrée ne valide pas FR-F09 (Phase 4). Phase 2 EN COURS, Phase 3 À FAIRE.
- Index local reconstruit après comparaison complète à 3872a00 sur cette branche, sans remplacer de fichier.

#### Bilan de lot — 2026-11-30, maintenance et sauvegarde préalable FR-C08
- Durée non chronométrée. Phase 2 EN COURS, Phase 3 À FAIRE ; FR-C08 FAIT PC pour mode durable/versionné, bannière, blocage nouvelles opérations lourdes, suspension auto-réparation et copie SQLite préalable aux services.restart en mode maintenance. Aucun reboot/redémarrage automatique ajouté, pas de clôture Phase 2 ni de validation Phase 4.
- Mode désactivé en migration0011, cache fail closed avant chargement au startup, autorité DB/contrôles serveur et API admin confirmations/version ; lecteurs voient la bannière (poll 30 s, retard d'affichage possible sans effet sur gardes). Collecte/auth/lectures continuent ; opérations déjà engagées ne sont pas interrompues/drainées. Gardes profils/thermique conservées pour la copie.
- Copie SQLite WAL cohérente par API native stdlib, sans dépendance/service nouveau : destination privée serveur off (vide) par défaut, root0700/fichier0600/O_NOFOLLOW/O_EXCL/FD parent, plafond 128 Mio par défaut et 7 copies maximum, réserve16Mio, scan1000, deadline coopérative30s ; quick_check et SHA-256 streaming64Kio/fsync/publication sans écrasement. Thread récolté avant fermeture FD même après plusieurs annulations. Aucune purge automatique ni téléchargement HTTP/chemin exposé. Exception technique aux CRUD ORM explicitée pour l'API backup native et PRAGMA fixes ; aucun SQL client.
- Intention/audit avant effet, ready après publication/commit versionné, failed/unknown conserve le mode actif ; crash running→unknown, finalisation obsolète sans écrasement de version. Restart service manuel pendant maintenance exige snapshot ready <900s présent/privé/régulier/mono-lien/propriétaire/taille valides ; budget whitelist/RBAC/audit existants. Vérification de présence, pas signature cryptographique anti-adversaire même UID ni transaction DB↔commande atomique.
- Preuve finale : `python3 scripts/validate.py` réussi — **153 tests backend, 87,93 %**, **30 tests frontend**, Ruff lint/format **65 fichiers**, mypy strict **33 modules**, TS/ESLint/Prettier/build. Upgrade 0001→0011 et Alembic check sans dérive sur DB temporaire. JS **89,27 Ko gzip**, CSS **2,49 Ko gzip**. Vraie restauration d'essai uniquement dans base temporaire distincte (comptes lisibles, état maintenance conservé), pas de restauration production. Échecs intermédiaires syntaxe closing et test unitaire sans lifespan/cache corrigés avant validation complète ; fixture cache isolée pour tous tests.
- Fichiers : maintenance_mode.py/sqlite_backup.py, core/config.py/database.py, migration0011, main/monitoring/power/auto_repair/service_actions, fixture/test_maintenance_mode, MaintenanceModePanel/Dashboard/tests, .env.example et docs/MAINTENANCE_PHASE2.md. Aucune modification réseau/Termux, aucun service réel redémarré, aucun fichier de données/dépôt supprimé ; seuls artefacts de tests temporaires manipulés.
- Risques/retour arrière : copie DB sensible NON CHIFFRÉE (FR-F09 toujours À FAIRE Phase 4), ni fichiers NAS ni secrets env exportés ; ne jamais publier/placer sous cleanup/logs. Limites disque sans purge, orphelins possibles après crash, pas de confinement face au même UID, stockage local normal uniquement (pas bind/distant), délai I/O coopératif pas hard realtime. Restauration ancienne DB peut ressusciter sessions révoquées : procédure production de révocation/rotation clé et test sécurité Phase 4 encore à faire. Mode off permet les nouvelles opérations mais n'annule pas un effet engagé ; désactivation copies par retrait config, anciennes copies conservées. Rollback schéma par restauration pré-upgrade. RAM/CPU/Android réels REPORTÉS, pas de KPI prétendu.
- Écarts restants : FR-B03 PARTIEL (logs tiers à schéma sûr), FR-D05/D08 À FAIRE. Aucun Must abandonné, pas de scope matériel utilisé pour masquer une fonction absente.
- Prochaines actions (max 5) : logs tiers sûrs FR-B03 ; règles actionnables FR-D05 ; test notification UI FR-D08 ; recette sortie Phase 2 PC/mock ; NAS Phase 3 ensuite.
- Publication : code FR-C08 commité/poussé `65112ab` sur arena/d03b1620-phonenas ; PR brouillon #1 mise à jour (titre, périmètre et preuves 153/30), sans fusion, main inchangée. `gh pr edit` a échoué sur le champ GraphQL Projects classic obsolète ; mise à jour REST via `gh api PATCH pulls/1` réussie, état draft confirmé. Pas de problème de connexion GitHub.

### Session 2026-11-30 — Test de notification UI FR-D08
- EN COURS : envoi de diagnostic explicite admin, double flag off, confirmation, limites durables et outbox distincte des incidents, revérification du compte avant réseau ; Telegram/ntfy/e-mail/SMS via adaptateurs existants, tests mock seulement. Pas de destinataire/contenu libre depuis API, aucun envoi réel. Phase 2 EN COURS, Phase 3 À FAIRE.
- Index réaligné après comparaison intégrale des fichiers à b1eea9a sur la même branche, sans remplacement.

#### Bilan de lot — 2026-11-30, test notification UI FR-D08
- Durée non chronométrée. FR-D08 FAIT PC/mock, Phase 2 EN COURS, Phase 3 À FAIRE. Registre initial FR-D08 « À FAIRE » conservé comme historique ; le présent bilan le remplace pour l'état courant. Aucun critère matériel déclaré passé.
- Diagnostic admin explicite via API stricte et panneau : deux flags false par défaut (notifications et notification_tests), canal déjà configuré, confirmation, message serveur fixe sans destinataire/contenu libre. GET admin historique50 et booléens de configuration sans secrets ; POST202 pending n'est jamais présenté comme preuve de livraison. Opérateur/lecteur refusés. Réception/lecture distante non garantie même si transport sent.
- Migration additive0012 : outbox distincte des incidents, compteur durable une demande/compte/min et trois globales/min, capacité8 et expiration120s, worker existant batch4 après alertes ; pas de nouveau service/dépendance. Compte toujours admin actif, flags/configuration/fraîcheur revérifiés, pending→sending/audit commités avant transport. Crash/annulation/timeout→unknown sans replay automatique ; demandes périmées/révoquées skipped. Résultats audités y compris récupération de sending abandonné. Flags off = dispatcher sans lecture/écriture DB ni réseau. Après réactivation, une intention encore fraîche peut repartir : limite explicitée, pas de promesse d'annulation rétroactive.
- Adaptateurs Telegram/ntfy/e-mail/SMS existants réutilisés via send_text interne, pas de texte issu du navigateur ; anciens envois d'alertes conservés/testés. SMS coût possible, ntfy HTTPS/port/credentials/query validés, aucune sortie brute/erreur HTTP/secret exposée. SMTP thread/DNS sans garantie de rappel/hard deadline, issue inconnue potentiellement livrée ; mono-worker et rétention des tests/audits restent limites documentées.
- Preuve finale : `python3 scripts/validate.py` réussi — **168 tests backend, 87,65 %**, **35 tests frontend**, Ruff lint/format **68 fichiers**, mypy strict **34 modules**, TS/ESLint/Prettier/build. Upgrade temporaire 0001→0012 et Alembic check sans dérive. JS **90,10 Ko gzip**, CSS **2,49 Ko gzip**. Tests ajoutés : quatre canaux fixes, intention durable et pas d'incident, rate/capacité, rôles/config/confirmation/champs inconnus, révocation/expiry/off, crash/cancel/timeout et échec d'intention, absence de secret/API, UI sans succès inventé. Tests de transports antérieurs toujours verts.
- Fichiers : app/notification_tests.py, notifications.py, core/config.py/database.py, migration0012, main/conftest/test_notification_tests, NotificationTestPanel/Dashboard/tests, .env.example et docs/MAINTENANCE_PHASE2.md. Aucun envoi réel : HTTP MockTransport, adaptateurs simulés et DB temporaire ; aucune modification réseau/Termux ou données de production.
- Risques/rollback : nouveaux tests manuels après une issue inconnue peuvent doubler un message ; cooldown ne signifie pas exactly-once. Flags off bloquent les tentatives futures, pas un paquet engagé. Pas de rétention auto supplémentaire, historique/admin global sans destinataires, pas de quota multi-processus garanti. Rollback schéma par restauration pré-migration ; Android/permissions/SMS/coûts/egress et KPI CPU/RAM réels REPORTÉS. Répertoires/sources/flags d'effets réels restent non activés.
- Écarts restants : FR-B03 PARTIEL (logs tiers à schémas sûrs) et FR-D05 À FAIRE ; pas d'abandon de Must, pas de clôture prématurée ni de passage Phase 3 annoncé.
- Prochaines actions (max 5) : logs tiers sûrs FR-B03 ; règles actionnables FR-D05 ; recette de sortie Phase 2 PC/mock ; démarrage NAS Phase 3 ; sécurité Phase 4 ensuite.
- Publication : lot FR-D08 commité/poussé `6c883b9` sur arena/d03b1620-phonenas ; PR #1 mise à jour via gh REST (preuve 168/35), draft confirmé, aucune fusion ni modification de main.

### Session 2026-11-30 — Recette de sortie Phase 2 demandée
- EN COURS : FR-D05 actions fermées déclenchées par épisodes (service/profil/nettoyage) avec intention durable, opt-in, anti-boucle et réévaluation avant effet ; FR-B03 adaptateurs de logs tiers à schémas fermés, sans exposition de secrets. Recette complète ensuite, aucun abandon de Must ni clôture sans preuve ; matériel toujours REPORTÉ. Index restauré après comparaison intégrale à 03b69bd, aucun fichier remplacé.

#### Bilan de session — 2026-11-30, FR-D05 et FR-B03
- Durée non chronométrée. FR-D05 FAIT PC/mock : API/UI admin de politiques fermées par règle, historique opérateur, désactivation, confirmation activation ; restart whitelist/budget partagé, profils internes, cleanup avec aperçu/confirmation humaine. Notifications via règle source existante. Double opt-in off, anti-boucle durable par épisode, réévaluation avant effet, aucune commande/envoi réel.
- FR-B03 FAIT PC/mock pour les formats documentés : safe-json, HTTP common/combined, sshd ISO et statut runit. Tail borné filtré diffusé par SSE existant ; pas de texte libre brut ni URI/adresse/identité. Formats inconnus exclus, support non universel explicitement documenté. Validation réelle services/Termux REPORTÉE.
- Fichiers principaux : app/automations.py, log_parsers.py, service_logs.py, service_actions.py, power.py, scheduler.py, core/config.py et database.py ; migration additive 0013 ; AutomationsPanel/LogsPanel/Dashboard ; tests backend et frontend ; .env.example et docs/MAINTENANCE_PHASE2.md.
- Preuve : `python3 scripts/validate.py` termine avec succès : Ruff 73 fichiers, mypy 36 modules ; 186 tests backend, couverture affichée 87 % (3259 instructions, 415 manquantes), seuil 70 % respecté ; Alembic upgrade head + check sans dérive sur SQLite temporaire ; ESLint/TypeScript/Prettier OK ; 39 tests frontend/11 fichiers ; build JS gzip 91,43 kB, CSS 2,49 kB. React Router avertissements de migration v7 non bloquants. Tests incluent révocation, modification règle/politique/cible, maintenance, données périmées, absence de replay après crash et cleanup confirmé.
- Risques/rollback : mono-worker obligatoire ; pas d'atomicité DB/effet externe ni exactly-once ; inconnus à inspecter sans retry automatique ; rétention physique des historiques non automatisée ; flag off n'annule pas un effet engagé. Migration downgrade volontairement refusé : restaurer copie pré-upgrade application arrêtée. RAM/CPU, Android natif et transports réels REPORTÉS, aucune mesure inventée.
- **Écarts au cahier / état de sortie** : les deux derniers points identifiés lors des sessions précédentes sont livrés, mais la vérification exhaustive du registre retrouve encore FR-B06/B07/C06 (Should) et FR-B08/C09/C10 (Could) sans preuve de réalisation. Ces fonctions ne sont PAS reclassées en tests matériels et ne sont PAS abandonnées silencieusement. Phase 2 reste EN COURS en attendant leur traitement explicite et la recette globale ; Phase 3 À FAIRE. Le registre initial est conservé comme historique ; ce bilan constitue l'état des deux exigences livrées.
- Prochaines actions (max 5) : ports/services FR-B06 ; checks fermés FR-B07 ; suggestions processus FR-C06 ; statuer/implémenter Could B08/C09/C10 puis recette de phase ; NAS Phase 3 après sortie effective.

### Session 2026-11-30 — Suite Phase 2, FR-B06
- EN COURS avant code : inventaire TCP en écoute et sockets UDP liées, lecture bornée /proc sans commande réseau ni résolution DNS ; rattachement uniquement par inode des descripteurs du PID supervisé. Aucun scan de ports distant, aucun changement réseau. Permissions refusées/limites doivent rester visibles comme résultat partiel ou indisponible. Tests simulés puis validation globale ; Phase 2 EN COURS, Phase 3 À FAIRE.
- Index local restauré après comparaison octet à octet avec le commit distant 33a6427, aucune différence ni remplacement de fichiers.

#### Bilan de session — 2026-11-30, ports locaux FR-B06
- Durée non chronométrée. FR-B06 FAIT PC/mock : API GET /api/v1/services/ports et panneau lecture volontaire, rôles opérateur/admin côté serveur (lecteur 403), TCP LISTEN + UDP non connectés IPv4/IPv6 ; rattachement inode→PID supervisé frais, aucune attribution par numéro de port. Échantillon absent/périmé désactive le rattachement ; données incomplètes explicitement partial/unavailable. Le tableau courant B06 est actualisé ; l'historique À FAIRE reste conservé dans les sessions précédentes.
- Fichiers : backend/app/service_ports.py et main.py ; backend/tests/test_service_ports.py ; frontend/src/components/ServicePortsPanel.tsx, pages/Dashboard.tsx, test/ServicePortsPanel.test.tsx ; docs/MAINTENANCE_PHASE2.md et présent suivi. Aucune dépendance ni migration supplémentaire.
- Preuve : `python3 scripts/validate.py` OK : Ruff 75 fichiers, mypy 37 modules ; 191 tests backend (37,01 s), couverture affichée 87 % (3357 instructions, 423 manquantes), 41 tests frontend/12 fichiers ; Alembic head/check sans dérive ; ESLint/TypeScript/Prettier/build OK. JS gzip 92,04 kB, CSS 2,49 kB. Cinq tests backend nouveaux : inode vs port, TCP établi exclu, UDP/IPv6, absence/erreurs/limites, cache/échantillon absent, authentification et RBAC ; deux tests UI : demande explicite/diagnostic partiel et refus sans faux succès.
- Sécurité/limites : pas de commande ou scan réseau, aucune adresse/ligne de commande/inode exposée ; huit PID directs, 256 FD/PID, 256 Kio/table, 512 résultats, deadline coopérative 1 s hors boucle asyncio, cache RAM 10 s. Starttime vérifié pendant lecture mais courses antérieures PID/socket possibles : diagnostic best effort seulement, jamais base d'autorisation d'une action. Pas d'enfants ni d'exhaustivité inter-UID. Android/SELinux et accessibilité LAN réelle REPORTÉS ; mémoire/CPU réels non mesurés.
- Rollback : retirer route/panneau sans restauration DB ; aucun effet système engagé. Aucun réseau/Termux de production touché, aucun critère matériel validé implicitement. Phase 2 EN COURS, Phase 3 À FAIRE.
- Prochaines actions (max 5) : FR-B07 checks HTTP/TCP/commande strictement fermés ; FR-C06 suggestions processus ; B08/C09/C10 sans abandon silencieux ; recette globale Phase 2 ; NAS Phase 3.

### Session 2026-11-30 — Finalisation intégrale Phase 2 demandée
- EN COURS avant code : FR-B07 checks HTTP/TCP/commande nommée configurés côté serveur, off sans opt-in, destinations IP LAN/loopback seulement et aucun appel réel pendant les tests ; FR-C06 diagnostic processus lecture seule sans kill ; FR-B08 déclaration services par configuration sans code ; FR-C09 régression disque avec refus de prévision non fiable ; FR-C10 recommandations explicites sans action implicite. Traitement séquentiel puis recette consolidée, aucun Should/Could abandonné silencieusement. Matériel REPORTÉ selon décision utilisateur, Phase 3 non ouverte avant sortie.
- EN COURS sécurité avant clôture : audits npm/PyPI exécutés. Ancien lock npm : 10 alertes (2 critiques/3 élevées, dont outillage Vitest/tinypool et React Router/zod) ; environnement Python dev : pip/setuptools anciens et pytest 8 signalés. Mise à niveau des mêmes bibliothèques/outils, sans nouveau service/DB/dépendance lourde ; Vite 6 maintenu plutôt que Vite 8/Rolldown pour limiter le changement. Recette et audits seront rejoués après correction, pas de clôture avec ces alertes connues.

#### Bilan final de session — 2026-11-30, sortie du développement Phase 2 (v0.2.0)
- Durée non chronométrée. Demande « ne pas s'arrêter avant fin Phase 2 » traitée jusqu'à la recette consolidée : FR-B07/C06 et les Could B08/C09/C10 maintenant FAIT PC/mock, sans abandon de Must/Should/Could. **Développement Phase 2 FAIT et recette PC/mock validée**, J3 simulé UI + API auditée ; **J3 réel et compatibilité/KPI matériels REPORTÉS** selon décision utilisateur. Phase 3 prochaine, pas encore implémentée ; Phase 4 non revendiquée. Les états EN COURS antérieurs restent historiques ; tableaux/checklist actuels actualisés avec preuves.
- FR-B07 : configuration Pydantic fermée/huit sondes uniques, HTTP GET sans corps/redirection/proxy/DNS/secrets, TCP IP LAN/loopback et commande nommée sv status ; provider isolé/deadlines/concurrence deux/off par défaut, catalogue API sans cible et métriques `custom_health.<nom>` réutilisables en alertes. Aucune sonde réelle activée. FR-B08 : noms runit déclarés par environnement privé sans code, validation au démarrage, catalogue visible après redémarrage approuvé ; aucune installation, permission de mutation distincte.
- FR-C06 : lecture processus même UID, CPU par delta/starttime + RSS, top 20, scans et cache bornés, absence de noms/arguments sensibles, suggestions sans kill. FR-C09 : régression de l'espace libre horaire sept jours, seuils R²/fraîcheur/couverture et refus de prévision non fiable. FR-C10 : conseils fraîcheur/thermique/disque et batterie pleine sur 72 heures complètes observées (minimum, 60 mesures/h, actuel frais), sans écriture sysfs/limite de charge ni mutation implicite. Panneau Diagnostics accessible avec états inconnus/partiels explicites.
- Fichiers principaux : check_config.py, custom_checks.py, process_advice.py, advisory.py ; intégration config/main/monitoring ; tests nouveaux test_custom_checks.py/test_advisory.py et DiagnosticsPanel.test.tsx ; DiagnosticsPanel/Dashboard ; pyproject/package/lock/version ; README et guides services/maintenance ; nouveau docs/RECETTE_PHASE2.md avec matrice complète et écarts. Aucune nouvelle migration (head 0013), aucun moteur/service permanent supplémentaire.
- **Preuve finale après corrections sécurité** : `python3 scripts/validate.py` OK ; Ruff 81 fichiers, mypy strict 41 modules, **216 tests backend** (36,00 s), couverture **87,78 %** (3576 instructions/437 manquantes), Alembic upgrade 0001→0013 + check sans dérive sur SQLite temporaire ; ESLint/TypeScript/Prettier/build OK ; **44 tests frontend/13 fichiers**. Bundle après React Router corrigé : JS **103,05 kB gzip**, CSS **2,49 kB gzip**, HTML 0,35 kB (budget <400 Ko respecté). Pas de mesure RAM/CPU téléphone prétendue.
- Sécurité dépendances : audits initiaux non ignorés ; mises à niveau mêmes outils/bibliothèques Vite 6.4.6, Vitest 4.1.12, React Router 7.18.7, i18next 26.7.2, zod 4.6.7 ; pytest >=9.0.3/pytest-asyncio >=1.3 et pip/setuptools venv actualisés. React 18 conservé, pas de nouvelle dépendance lourde/Vite 8/Rolldown. npm 10 échouait sur résolution peers (edgesOut) ; lock régénéré via npm 11, puis **npm ci sous npm 10 validé**. Node >=22.12 requis pour build, CI déjà Node 22. `npm audit` final : **0 alerte** ; `pip-audit --vulnerability-service pypi` final : **0 vulnérabilité connue signalée**, seul paquet local phonenas-backend 0.2.0 non publié exclu ; `pip check` OK. Ces scans ne constituent pas une preuve d'absence de faille ni la Phase 4 complète.
- **Écarts au cahier et risques** : détails exhaustifs dans docs/RECETTE_PHASE2.md : routes actuelles et UI intégrée ; checks configurés serveur/pas de shell libre ; logs tiers normalisés seulement/rotation logs propres ; profils/services appliqués séparément ; cleanup toujours confirmé ; mono-worker, pas d'atomicité DB/effet ou garantie exactly-once, rétention physique de certains historiques non automatisée ; limites même UID/montages/PID et diagnostics échantillonnés ; copie SQLite maintenance NON CHIFFRÉE (FR-F09 Phase 4). Aucune de ces limites n'est présentée comme preuve matérielle ; aucun réseau/hotspot/MikroTik/NAT/DNS/firewall/Termux production touché. Recommandations purement informatives.
- Rollback : flags off et application arrêtée ; restauration de la copie pré-migration si retour schéma nécessaire, pas de downgrade destructif automatique. Nouveaux diagnostics sans mutation/schéma ; rétrograder outils/lock nécessite reconsidérer les avis de sécurité, pas réintroduire silencieusement les versions vulnérables.
- Décision de sortie : passage au développement Phase 3 autorisé par les consignes permanentes, **sans** prétendre que J1/J2/J3 matériels ou l'acceptation globale 1.0 sont acquis. Prochaines actions (max 5) : cadrer racines NAS/quotas et migrations Phase 3 ; explorateur sécurisé ; transferts/corbeille ; partage/WebDAV/sauvegardes ; recette sécurité NAS avant Phase 4. Les essais matériels reportés restent inscrits jusqu'à la fin du développement.
- Publication confirmée : implémentation/recette v0.2.0 commit **b5fa147**, poussé uniquement sur arena/d03b1620-phonenas ; PR #1 actualisée « finaliser la Phase 2 — administration v0.2.0 (PC/mock) », ouverte en brouillon, aucune fusion/main modifié. CI de ce commit **réussie** côté push [47186368620](https://github.com/Kevtreh/PhoneNAS/actions/runs/47186368620) et PR [47186373682](https://github.com/Kevtreh/PhoneNAS/actions/runs/47186373682), backend et frontend verts. Le job audit historique CI est informatif (`|| true`) : la preuve « zéro alerte » ci-dessus vient des audits locaux explicites, pas de sa seule coche verte. Annotation non bloquante : anciennes actions checkout/setup utilisent Node 20, forcé Node 24 par GitHub ; modernisation de ces wrappers à suivre en stabilisation, sans confondre avec le runtime applicatif/build Node 22 validé.

### Session 2026-11-30 — Ouverture Phase 3 NAS
- EN COURS avant code : demande explicite de réaliser toute la Phase 3 avec autonomie de décision. Priorité Must : moteur de chemins par descripteurs sans suivi de symlinks, racines dédiées configurées serveur, espaces utilisateur, quotas, explorateur et transferts bornés ; puis corbeille/partage/WebDAV/sauvegardes et Could selon faisabilité. Aucun montage, paquet/service Termux ou accès production lancé. Toute fonction non réalisée restera ouverte, pas confondue avec les essais matériels REPORTÉS. Base distante comparée octet à octet avant restauration de l'index local, aucune différence.

#### Bilan de session — 2026-11-30, socle NAS Phase 3 (pas de clôture)
- Durée non chronométrée. Implémentation effective nas_fs.py/nas.py et panneau NasPanel intégré : racines privées/espaces user-ID, chemins par dir_fd/no-follow, refus liens physiques et types spéciaux, quotas cumulés incluant temporaires/corbeille ; dossiers, déplacement/renommage atomique sans remplacement via renameat2, uploads multi-fichiers séquentiels par blocs avec reprise réseau dans l'onglet, Range simple, aperçus bornés, corbeille persistante/restauration/purge de fichiers et dossiers, SHA-256 doublons sans suppression, espace/indice USB read-only. Defaults NAS off ; aucun dossier réel de téléphone/montage/service réseau touché.
- Migration additive **0014** nas_trash ; intentions persistantes avant déplacement/purge, résultats inconnus après interruption non rejoués automatiquement. Audit avant mutations, rôle opérateur/admin uniquement pour écrire dans son propre espace ; lecteur voit seulement ses fichiers. Quota inclut toutes les racines, huit sessions upload maximum/un transfert par compte ; deux réceptions de bloc maximum, 1 Mio/bloc et délai 10 s, transferts lourds suspendus en maintenance/pause/thermique.
- Preuve : `python3 scripts/validate.py` OK — Ruff 85 fichiers, mypy strict 43 modules ; **239 tests backend** (43,66 s), couverture **87,39 %** (4156 instructions, 524 manquantes), **47 tests frontend/14 fichiers** ; Alembic 0001→0014/check sans dérive ; ESLint/TypeScript/Prettier/build OK. JS gzip 105,18 kB/CSS 2,51 kB. Tests NAS : 23 cas dont path traversal/dot/dotdot/encodages, symlink/hardlink, permissions, sessions/offset/limites/expiration/annulation, droits lecteur/isolation, overwrite refusé, Range, audit préalable indisponible, dossier renommé/corbeille/restauré/purgé, quota corbeille, maintenance, texte HTML rendu inerte/binaire refusé, doublons/storage sans mutation. Tests UI : off sans requête implicite, rôle lecteur sans mutation, annulation avant corbeille.
- Fichiers : config/database/main/scheduler/conftest ; nouveaux backend/app/nas.py, nas_fs.py, migrations/versions/0014_nas_trash.py, tests/test_nas.py ; frontend NasPanel/Dashboard/test ; .env.example et docs/NAS_PHASE3.md. Version demeure 0.2.0 tant que Phase 3 non clôturée, pas de v0.3 prématurée.
- **Écarts/risques ouverts, pas masqués comme matériel** : transfert reprenable seulement en RAM/onglet et pendant une heure ; reboot laisse orphelins privés non auto-purgés ; inventaires FS synchrones bornés mais stockage lent peut bloquer boucle ; quota applicatif mono-worker pas quota noyau ; aucun confinement contre même UID/bind-mount même périphérique ; renameat2 absent → refus fermé ; aperçu média par blob ≤8 Mio (pas encore streaming média intégral) ; Range simple sans suffix/multipart ; réconciliation d'intentions DB/FS après crash manquante. Détails dans docs/NAS_PHASE3.md.
- **Phase 3 EN COURS, demande non encore entièrement satisfaite** : FR-E01→E05/E11/E12 PARTIELS jusqu'à recette/revue finale ; FR-E06 partage, FR-E07 WebDAV, FR-E08 SFTP/SMB selon faisabilité, FR-E09/E10 sauvegardes/rapports/intégrité À FAIRE. J4 non acquis. Aucune de ces absences n'est un report matériel ; aucun Must/Should/Could abandonné. Les assertions finales « pas encore terminé » remplacent tout éventuel raccourci d'état, pas la demande de poursuivre.
- Rollback : NAS off + API arrêtée ; sauvegarder les données NAS séparément, retour schéma par copie cohérente pré-0014, aucun downgrade destructif automatique. Activer NAS implique purge définitive de la corbeille après rétention, à revoir explicitement avant toute activation réelle. Prochaines actions (max 5) : robustesse/reprise durable et réconciliation ; partage temporaire ; WebDAV ; sauvegardes/rapports/intégrité et SFTP/USB faisabilité ; recette complète J4 sécurité/quotas/restore.

### Session 2026-11-30 — Phase 3, durabilité des transferts FR-E02
- EN COURS avant code : remplacer les sessions upload RAM/FD par des réservations ORM persistantes, offsets validés après fsync, empreinte racine/espace/temporaire, états de finalisation incertains sans rejeu aveugle ; reprise API après redémarrage et UI après reconnexion par sélection du fichier. Migration additive, tests de crash/droits/quotas avant statut. Partage/WebDAV/sauvegardes restent ouverts, pas de changement production.

#### Bilan de session — 2026-11-30, transferts NAS durables (FR-E02)
- Durée non chronométrée. Remplacement réel des uploads RAM/FD par module nas_uploads.py et table ORM/migration additive **0015**. Réservations persistantes liées au compte, empreinte de racine/espace, device/inode du temporaire ; offset commité après pwrite+fsync, ouverture/fermeture FD à chaque requête. Quota revérifié avant bloc/finalisation ; huit réservations globales/un compte, deux blocs reçus/en attente/commités maximum, corps 1 Mio/10 s.
- Reprise après redémarrage démontrée dans **un nouveau processus Python** qui ouvre sa propre connexion à la SQLite temporaire, recharge maintenance/profil et poursuit l'offset 3→6 sans session/FD hérité. Test crash après fsync avant commit : queue écrite mais offset serveur inchangé, réécriture depuis dernier offset accepté. Publication renameat2 sans écrasement + fsync dossiers ; intentions creating/publishing/cancelling durables, réconciliation sur confirmation par identité **sans rejouer déplacement/suppression**. Destination/racine/temporaire remplacés → refus fermé, aucun nettoyage aveugle.
- UI : réservations relues après connexion ; sélection du fichier de même taille puis SHA-256 de son préfixe comparé côté serveur, aucun mélange silencieux d'un préfixe différent. WebCrypto/contexte sécurisé requis pour reprise UI ; fichiers UI ≤64 Mio, API selon limite serveur ≤1 Gio. Réservation 24 h, expiration interdit reprise mais permet annulation explicite ; pas de bearer/File persisté dans localStorage. Download complété avec suffix Range et HEAD sans corps ; multipart Range refusé.
- Preuve globale : `python3 scripts/validate.py` OK, Ruff **88 fichiers**, mypy **44 modules**, **255 tests backend** (47,19 s), couverture **86,27 %** (4349 instructions, 597 manquantes ; seuil 70 % respecté), **49 tests frontend/14 fichiers**, Alembic **0001→0015** + check sans dérive, ESLint/TypeScript/Prettier/build OK. JS gzip **105,88 kB**, CSS **2,51 kB**. Seize nouveaux cas backend incluant second processus, crash offset/publication/annulation, réconciliation, intégrité prefixe, expiration/quota/ownership/RBAC, Range suffixe/HEAD ; deux nouveaux tests UI de réservation/réconciliation confirmée et mauvaise taille sans requête de reprise.
- Fichiers : nouveaux app/nas_uploads.py, migrations/versions/0015_nas_uploads.py, tests/test_nas_uploads.py ; database/main/nas/conftest/test_nas ; NasPanel et ses tests ; guide docs/NAS_PHASE3.md actualisé. FR-E02 reste PARTIEL pour recette globale Phase 3/revue restante, mais la limite historique « reprise en mémoire/onglet seulement » est désormais corrigée pour les **nouveaux transferts 0015**, pas pour les anciens temporaires.
- Risques/écarts/rollback : mono-worker obligatoire et pas de transaction atomique DB/FS ; I/O/verification hash synchrones bornées à deadline coopérative peuvent bloquer sur stockage lent ; same-UID/bind mounts pas confinés. Réservations expirées conservées jusqu'à décision explicite, comptes désactivés peuvent bloquer des slots, rétention physique de métadonnées pas automatisée. Anciens temporaires pré-0015 jamais adoptés/purgés automatiquement : terminer/annuler les anciens transferts avant migration ; sinon inspection manuelle API arrêtée. NAS off par défaut, aucun trafic/montage/effet téléphone production. Retour schéma par sauvegarde cohérente pré-migration, pas de downgrade destructif.
- Phase 3 **EN COURS**, J4 non acquis ; partage FR-E06, WebDAV FR-E07, SFTP/SMB selon faisabilité FR-E08, sauvegardes/rapports/intégrité FR-E09/E10 encore À FAIRE, pas reclassés en tests matériels. Prochaines actions (max 5) : liens temporaires ; WebDAV ; sauvegardes/intégrité/restore ; faisabilité SFTP/USB ; recette consolidée et revue des limites restantes. Android/USB/KPI restent REPORTÉS selon décision utilisateur.

- Complément preuve finale après ajout du test UI de refus de préfixe : nouvelle exécution complète `python3 scripts/validate.py` réussie, **255 backend / 50 frontend**. Le troisième test UI nouveau vérifie qu'un préfixe refusé par le serveur empêche tout PATCH et toute publication. Les chiffres 49 tests frontend ci-dessus décrivent le passage précédent ; le présent résultat de 50 les remplace sans effacer l'historique.
- Publication : **7ba2874** poussé uniquement sur arena/d03b1620-phonenas, PR #1 actualisée et toujours brouillon, aucune fusion/main modifié. CI PR **47300005011 réussie**, backend/frontend verts (https://github.com/Kevtreh/PhoneNAS/actions/runs/47300005011). Job audit CI historique informatif (`|| true`), ne sert pas de preuve d'absence de vulnérabilité. Avertissement non bloquant wrappers actions Node 20 forcés Node 24, runtime build Node 22 validé. Aucun essai réel Android/réseau prétendu.

### Session 2026-11-30 — Connecteurs cloud et partage FR-E06
- EN COURS avant code : utilisateur autorise l'évaluation Vercel/Supabase et les décisions d'optimisation. Connecteurs enabled interrogés en lecture seule : Supabase liste zéro projet accessible ; Vercel recherche phonenas zéro projet. Décision local-first : pas de migration SQLite/Auth/stockage privé vers le cloud, pas de nouveau service permanent/facturable ni exposition NAS implicite. Préparer une prévisualisation Vercel isolée, sans réseau/secret/données réelles ; Supabase réservé à extension distante explicitement validée ultérieurement (pas de bénéfice inventé).
- EN COURS FR-E06 : liens à jeton haché, fragment navigateur non journalisé, mot de passe optionnel Argon2id, compte propriétaire actif/revocation/expiration/compteur durable avant flux ; double opt-in NAS/partage off, aucune ouverture réseau. Tests locaux seulement, puis recette.
- FAIT (implémentation + tests PC/mock uniquement) FR-E06 : ORM/migration additive 0016, création/catalogue/révocation par propriétaire opérateur/admin ; invité POST sans cookie, secret fragment une fois/haché en SQLite, Argon2id optionnel, expiration/révocation/compte actif/rôle/empreinte revérifiés, quota durable avant flux/audit. Double opt-in off. Taille 64 Mio, quatre flux, admission bornée et slots Argon2 partagés. Tests : concurrence dernière unité, DB commit échoué zéro octet et fermeture, limite/erreurs mot de passe, fichier/root/compte modifiés, expiration, révocation cross-owner refusée, rôle lecteur refusé, cap actifs, secret absent catalogue, UI confirmation/annulation/fragment nettoyé. Pas de validation matérielle/réseau réelle.
- FAIT outil de prévisualisation synthétique Vercel (code seulement) : entrée/build séparés, lecteur fictif, transport sans délégation réseau, CSP connect-src none, configuration dédiée et test ; validation/build CI inclus. Pas de déploiement/projet ni intégration Supabase runtime. Justification et conditions futures dans docs/CLOUD_OPTIONNEL.md. Supabase off-site chiffré reste À ÉVALUER, pas une fonction réalisée.
- Preuves `python3 scripts/validate.py` succès : Ruff 91 fichiers, mypy 45 modules, 268 tests backend/49,66 s, couverture 86 % (4533 instructions/637 manquantes), Alembic 0001→0016 et zéro dérive ; 55 tests frontend/16 fichiers, ESLint/Prettier/TS et deux builds OK. App JS 342,25 kB/107,47 gzip ; preview 154,75 kB/50,07 gzip. Aucun budget RAM/CPU matériel mesuré. Journal temporaire /tmp/phonenas-share-cloud-validation.log, non livré/non secret.
- Risques/limites : mono-worker ; compteur = demandes acceptées et non livraisons ; révocation ne coupe pas flux engagé ; historiques DB partages non purgés automatiquement ; admission RAM réinitialisée au redémarrage ; pas de Range invité ; périmètre même UID inchangé. Phase 3 EN COURS : WebDAV, faisabilité SFTP/SMB, sauvegardes/rapports/intégrité encore à implémenter ; J4 pas déclaré FAIT. Aucun changement réseau/production, aucun service permanent ajouté.
- Bilan session (2026-11-30, durée non chronométrée) : lot FR-E06 et outil cloud isolé ; fichiers backend nas_shares/config/database/main/migration/tests, frontend panneaux/routes/preview/tests/config, CI/validation/env/docs/suivi. Étapes suivantes : 1) CI distante et revue sécurité ; 2) WebDAV borné ; 3) faisabilité Termux SFTP/SMB ; 4) sauvegardes planifiées et rapports/intégrité ; 5) recette Phase 3 PC/mock puis matériel reporté. Date de référence session 2026-11-30 ; les mentions historiques d'une autre date ne constituent pas une preuve matérielle.

### Session 2026-11-30 — Phase 3 et Linear PHO-5
- EN COURS avant code FR-E07 : WebDAV intégré lecture seule bornée (OPTIONS/PROPFIND Depth 0/1/GET/HEAD), même authentification bearer révocable, confinement par utilisateur, off par défaut ; aucune dépendance XML externe ni ouverture réseau. Montage PC configurable par en-tête bearer (rclone), pas de promesse de compatibilité Windows Basic native.
- Linear utilisé : équipe PhoneNAS existante, ticket PHO-5 créé ; SUIVI reste référence, aucune donnée NAS/clé exportée. FR-E08–10 et recette globale restent EN COURS/À FAIRE, pas de clôture anticipée.
- FR-E07 implémentation/tests ciblés PC : 8 tests passent (XML borné sans parseur d'entrée, liens/traversées refusés, privé par compte, GET/HEAD/Range, mutations 405). Compatibilité limitée assumée allprop Depth 0/1 et bearer configurable ; montage OS natif Basic non implémenté, donc E07 PARTIEL jusqu'à recette client réelle.
- EN COURS FR-E09/E10 : module rsync local, profils administrateur en configuration (pas de paramètres commande API), cron sur boucle existante et réservation occurrence durable, snapshots séparés hors NAS, manifeste SHA-256 et restauration exclusive contrôlée par quota. Cette entrée décrit le lot démarré avant validation, pas un statut FAIT ; le démarrage de code a précédé cette précision du suivi. Aucun rsync installé/service lancé. Sources distantes et chiffrement hors-site non ajoutés implicitement.
- FAIT lot logiciel PC/mock FR-E09/E10 (périmètre dossiers locaux privés) : profils configuration ≤8, cron UTC boucle existante, DB réservation occurrence avant effet + recovery interrupted sans replay ; fournisseur rsync sans shell et timeout/enfant attendu ; snapshots/manifeste SHA-256, vérification et restauration dans nouveau dossier exclusive/quota. Panneau profils/rapports/backup/verify/restore confirmé. Migration 0017 additive. Pas de source distante ni chiffrement cloud, pas d'installation automatique. Détails/risques/écarts dans docs/NAS_PROTOCOLS_BACKUPS.md.
- FAIT étude/diagnostic FR-E08 : métadonnées recettes Termux OpenSSH/Samba/rsync lues, endpoint opérateur /nas/protocols découverte booléenne sans exécution. Service SFTP/SMB BLOQUÉ sur isolation hors UID commun et autorisation nouveau service/réseau, pas abandonné ni faussement implémenté.
- Validation complète PC/mock avant ajout du test rsync réel optionnel : `python3 scripts/validate.py` OK, Ruff 98 fichiers/mypy49 modules ; 294 tests backend/56,10s, couverture86% (4990 instructions/675 manquantes), Alembic0001→0017 sans dérive ; 57 tests frontend/17 fichiers, lint/format/TS/builds OK. JS réel345,63kB/108,39gzip, preview154,75kB/50,07gzip. Test J4 mock upload→partage invité→backup→corbeille→restore→download identique réussi.
- Ajout après cette recette : test réel rsync backup/verify/restore explicitement skipped si absent, CI exige exécutable réel avant pytest ; test ciblé sauvegardes16 passed/1 skipped local. Tentative compilation source dans /tmp arrêtée faute aclocal, puis archive release inaccessible via redirection ; aucun paquet/service installé, aucun succès réel prétendu. DAV9 tests passent, lecture seule allprop/prop Depth0/1 ; montage client PC encore À FAIRE (non matériel, non déclaré reporté).
- État global Phase3 EN COURS, pas de v0.3/J4 physique. Risques : inventaires synchrones bornés bloquants, mono-worker, capacités/historiques/partiels à surveiller, manifestes non signés et snapshots non chiffrés, pas de frontière contre même UID. Restauration/crash ne supprime/réadopte rien automatiquement. Budget RAM/CPU/latence Android et USB REPORTÉS seulement. Toutes les fonctionnalités manquantes restent visibles.
- Preuve finale ff6221b : validation complète relancée après test réel optionnel et borne capacité — 294 passed/1 skipped en60,99s, couverture86% (4991 instructions/675 manquantes), 57 frontend ; migration0017 sans dérive et builds OK. Skip local = rsync absent, pas un test réussi. CI GitHub **47305500997 success**, API jobs confirme backend étape « Fournisseur rsync réel requis pour la recette PC » success puis « Pytest + coverage » success ; frontend lint/TS/format/tests/builds success. Logs bruts distants inaccessibles (redirection results-receiver), nombre distant non affirmé. Audit CI informatif avec `|| true`, ne vaut pas preuve sans vulnérabilité.
- Linear **PHO-5** passé In Progress après lecture ticket/statuts équipe ; PR#1 attachée, commentaire preuves/limites ajouté. Pas de clôture ni d'assignation arbitraire. CI de l'ancien lot8b592c1 également observée success (47303427442 et47303422053).
- Bilan daté2026-11-30, durée approximative14min : phases0–2 inchangées, Phase3 EN COURS. Fichiers : backend nas_webdav/nas_backups/backup_fs/backup_config/config/database/main/monitoring/scheduler/migration0017/tests ; frontend NasBackupsPanel/Dashboard/tests ; env/CI/docs/suivi. Aucun changement prod/réseau ni donnée NAS privée exportée. Écarts : DAV lecture seule et montage client non prouvé ; SFTP/SMB service BLOQUÉ (étude réalisée, non abandonné) ; sauvegardes limitées dossiers locaux privés64Mio, non chiffrées. Prochaines étapes (max5) : 1) recette montage client DAV ; 2) décider/démontrer isolation SFTP/SMB avant accord service/réseau ; 3) revoir latence inventaires synchrones et budgets ; 4) recette J4/USB/Termux matériel à la fin ; 5) clôturer v0.3 seulement lorsque les critères/écarts sont réellement traités. Ne pas présenter cette session comme phase entièrement terminée.

### Session 2026-11-30 — Figma et recette cliente WebDAV
- EN COURS avant code : lever le manque de preuve client WebDAV avec un client tiers réel, isolé au test PC, sans nouveau serveur permanent/port/réseau production ; compléter les contrôles de compatibilité et revue des critères E01–E12. Phase3 reste EN COURS tant que les écarts sont ouverts.
- Figma : connecteur enabled interrogé via get_team_projects (contexte lié, aucun identifiant inventé), refus Invalid scope. Aucun fichier/donnée NAS lu/exporté, aucun achat/webhook/publication ; reconnecter Figma avec lecture si maquette souhaitée. Le design ne bloque pas les exigences NAS ; pas de promesse d'accès ni de fonctionnalité payante gratuite.
- Recette cliente ciblée réussie : vrai webdav4 0.11.0 + filesystem fsspec (dépendances **dev seulement**, aucun runtime Android), sans socket : adaptateur transporte ses vraies requêtes vers ASGI réel/auth/DB réelles de test, aucune réponse protocolaire mockée. Montage virtuel ls/open/read/seek, noms UTF-8/espaces/& et taille, refus mkdir, révocation propriétaire testés. Échec initial a identifié PROPFIND sans Depth côté client ; correction bornée : absence Depth →0, infinity explicite toujours refusé. Aucun montage FUSE/noyau matériel prétendu.
- EN COURS avant code FR-E04/E05 : fermer le manque de preuve crash de corbeille. Ajouter empreintes espace/objet persistantes avant déplacement, fsync dossiers, restauration/purge liées à l'identité enregistrée et réconciliation confirmée sans replay de rename/unlink. Anciennes entrées sans empreinte refusées en purge/restauration automatique : aucune adoption aveugle. Migration additive et tests panne requis avant FAIT.
- FR-E04/E05 lot codé, tests ciblés7/7 corbeille et test UI Inspecter réussis ; quota restauration corrigé pour agréger **toutes** les racines comme les uploads (test2racines ajouté). Lint/format/mypy50modules OK ; validation globale encore à relancer avant clôture. Pas de purge/adoption legacy, migration0018 additive documentée.
- EN COURS avant code FR-E03 : lecture média HTTP Range réelle sans fichier complet en Blob navigateur. Grant signé60s HttpOnly/SameSite strict, scope média distinct, lié session révocable/fichier/empreinte ; aucune clé/bearer dans URL. Grant court et média isolé des autres API, off avec NAS, pas de nouveau service/DB ni exposition publique.
- FAIT logiciel PC/mock après validation globale : média Range grant HttpOnly/type-audience séparés/TTL60s limité bearer/session révocable/fichier lié, aucune capacité URL ; tests11 backend+UI. Sonde USB isolée200ms positif/inconnu et alias/statvfs testés, pas de montage ni matériel prétendu. Corbeille migration0018/crash sans replay et quota cross-root validés globalement. Revue sécurité locale et matrice docs/RECETTE_PHASE3.md ajoutées ; table courante E01–E07/E09–E12 actualisée avec preuves, historique des PARTIEL préservé dans journaux.
- Preuve complète finale de ce lot : Ruff104fichiers/mypy51modules ; 316 backend passed/1 skipped (rsync absent local) en61,02s, couverture87% (5143 instructions/680 manquantes), 59 frontend/17fichiers ; Alembic0001→0018/check sans dérive ; formats/lint/TS/deux builds OK. JS346,47kB/108,63gzip, preview155,59kB/50,32gzip. Aucun nouveau service permanent/port/installation téléphone/cloud payant, main inchangée. Journaux /tmp éphémères, pas livrés comme données.
- État de sortie : périmètre M/S implémenté et validé PC/mock dans ses bornes documentées ; FR-E08 Could **BLOQUÉ service non implémenté**, pas abandonné. Demande de décision explicite de clôture logicielle avec réserve, pour éviter changement de périmètre silencieux. J4 physique et budgets/USB/Android REPORTÉS comme convenu ; aucune release v0.3 ni clôture globale déclarée avant décision.
- Preuve distante **affc923** : `gh run watch 47308666354 --exit-status` success ; frontend lint/TS/format/tests/builds verts, backend Ruff/mypy/presence rsync réel/pytest+coverage verts. Audit informatif `|| true` inchangé, avertissement wrappers actions Node20→24 non bloquant (pas la version de build front Node22). PHO-5 commentaire de preuves ajouté, ticket reste In Progress tant que décision E08 non prise.
- Bilan session2026-11-30, durée approximative18min : recette cliente tierce, récupération sûre corbeille, correction quota cumulatif, média Range sécurisé, sonde USB bornée et matrice de sortie. Fichiers backend nas_media/nas_trash_identity/nas/nas_fs/nas_webdav/nas_backups/auth inchangé/configDB+migration0018/tests/extra dev ; frontend NasPanel/tests ; docs NAS/RECETTE_PHASE3/SUIVI. Commits36dcd6a,a5bec27,affc923 poussés arena uniquement, PR#1 brouillon, main inchangée. Risques/écarts : SFTP/SMB non implémenté/bloqué, lecture seule DAV sans montage noyau, sameUID, legacy corbeille non adopté, budgets Android non mesurés. Prochaines étapes(max5) : 1) décision explicite sur clôture avec réserve E08 ; 2) si retenue, tracer réserve/état global sans prétendre E08 fait ; 3) si E08 exigé maintenant, concevoir isolation approuvée avant service/réseau ; 4) recette matérielle finale REPORTÉE ; 5) Figma lecture à reconnecter seulement si maquette utile. Aucune option payante activée.

### Session 2026-11-30 — Décision de clôture Phase 3 avec réserve E08
- EN COURS avant mise à jour : consigner le choix explicite utilisateur « Clôturer avec réserve E08 ». Décision : **Phase3 FAIT logiciel PC/mock avec réserve**, et non conformité matérielle/intégrale sans réserve. E08 demeure BLOQUÉ/non implémenté/non abandonné ; matériel REPORTÉ inchangé.
- Preuves inchangées : code affc923 + recette docs/RECETTE_PHASE3.md ; 316 backend passed/1 skip local rsync absent, couverture87%,59 frontend ; Alembic0018 sans dérive ; CI47308666354 success avec vrai rsync requis et pytest success. Changements de cette clôture documentaires uniquement, pas de faux rerun prétendu.
- PHO-6 créé après recherche sans doublon SFTP : réserve dédiée BLOQUÉ (titre/description ; workflow Backlog car aucun statut Blocked dans l'équipe). PHO-5 clôturé uniquement pour recette logicielle avec réserve et preuves, pas pour réalisation E08. Pas de nouveau service/réseau/installation ni activation cloud, aucun coût Figma ; refus Invalid scope reste documenté.
- Index Git de snapshot rétabli seulement après comparaison octet par octet de tous fichiers suivis distants58b05f4 (Differences:[]) ; aucune modification utilisateur écrasée, branche inchangée.
- Bilan daté2026-11-30, durée non chronométrée : fichiers SUIVI_PROJET.md et docs/RECETTE_PHASE3.md, PR#1 et Linear ; pas de changement runtime ni version0.2.0, pas de tag/release/merge/main/déploiement. Risques : E08 isolation/service, mêmes UID, inventaires synchrones, matériel/USB/codec/performance toujours non prouvés comme décrits. Prochaines étapes(max5) : 1) Phase4 sécurité À FAIRE ; 2) conserver PHO-6 bloqué jusqu'à isolation et accord service/réseau ; 3) recette matérielle finale reportée ; 4) reconnecter Figma lecture seulement si utile.

### Session 2026-11-30 — Demande terminer les phases 4 à 6
- EN COURS avant code : phase4 sécurité après clôture explicite phase3 PC/mock avec réserve PHO-6. Audit cahier/checklist : TOTP, exposition, sauvegarde chiffrée, sessions/UI, durcissement et VPN restent à traiter ; phases5–6 non ouvertes prématurément. Les fonctions absentes ne sont pas déclarées REPORTÉES matériel.
- Premier lot isolé FR-F08 : catalogue des sessions propres et révocation individuelle auditée (access+refresh invalidés côté serveur), UI et tests ownership/revocation ; aucun changement DB/secret/réseau/service. Puis validation complète avant FAIT. Demande globale phases4–6 EN COURS, pas satisfaite par ce seul lot.
- FR-F08 API/UI codées et tests ciblés2/2 backend verts (ownership même admin, révocation access+refresh, audit, catalogue100 sans hash/token). Aucun statut FAIT global avant tests UI/recette finale. Suite isolée FR-F02 EN COURS avant code : TOTP pyotp déjà dépendance runtime, secrets provisionnés localement hors API et hors Git en configuration privée, fenêtre ±1 et anti-rejeu durable, changement de politique invalide les sessions ; migration additive0019, pas de nouveau service/dépendance lourde.
- Validation globale lot auth (avant durcissement HTTP) réussie : journal /tmp/phonenas-phase4-auth-validation.log ; TOTP requis/anti-rejeu concurrent/politique/revocation/lockout et sessions/UI verts. Détails métriques à relever avant bilan. EN COURS avant code : middleware ASGI en-têtes sans tamponner flux/SSE, CORS non activé (même origine), HSTS uniquement production HTTPS effectif, docs interactives désactivées en production ; exemple nginx non appliqué. Aucun certificat/proxy/service réseau modifié.

- FAIT logiciel PC/mock FR-F02 et FR-F08 après recette globale : 332 backend passed/1 skip rsync local en63,05s, couverture86% (5212 instructions/710 manquantes), 62 frontend/19 fichiers ; Ruff110fichiers, mypy52modules ; Alembic0001→0019/check sans dérive ; TS/lint/format/deux builds OK. JS348,69kB/109,14gzip. Script prepare_totp.py linté séparément, test subprocess création exclusive0600/sans sortie secrète et aucun écrasement vert. Initial test lockout corrigé pour conserver l'échec IP précédent (pas de blanchiment au succès).
- Durcissement HTTP ASGI testé6cas (réponses/erreurs traitées, HSTS HTTPSproduction seulement, refus CORS, CSP spécifique préservée et chunks transmis sans buffering). Exemple nginx durci NON appliqué ; docs Swagger seulement dev/CDN inline explicitement documenté. TLS/proxy réel et réponses500 hors middleware restent à vérifier, pas de J5 acquis.
- Audits exécutés : npm0 avis ; pip-audit initial21 avis dans pip23.0.1/setuptools66.1.1 uniquement, corrigés par mise à jour outils locaux pip26.3/setuptools84.2.1 ; nouvel audit0 avis connus. CI modifiée pour audit bloquant et versions outils corrigées, pas de `|| true`, pas de dépendance runtime native ajoutée. Rapport public sans secret à résumer dans docs/SECURITE_PHASE4.md ; aucune installation téléphone.
- Guide docs/ACCES_DISTANT_VPN.md ajouté sans configuration réseau ; FR-F10 PARTIEL (guide réalisé, VPN réel non testé). FR-F07 panneau exposition/alertes et FR-F09 sauvegarde chiffrée/restauration restent À FAIRE. Phases5–6 À FAIRE ; aucune clôture globale de convenance. Avant chiffrement : demander accord sur dépendance éprouvée/compatible Termux, pas de crypto maison ni ajout lourd implicite.

- Suivi Linear : PHO-7 créé In Progress après recherche « Phase 4 » sans doublon ; PHO-6 reste réserve E08 inchangée. Lot codé TOTP/sessions/headers/audit à pousser ; demande terminer toutes phases toujours EN COURS. Aucun hardware/VPN/routeur activé, ne pas extrapoler résultat0avis local aux environnements futurs.

- Correctif complémentaire FR-F04 **de563ca** : configuration TTL access1–15min validée et rejet serveur des anciens JWT signés exp-iat>900s ; tests2cas ajoutés. Validation complète relancée : **334 backend passed/1 skip local**,64,60s, couverture86% (5212 instructions/709 manquantes), **62 frontend**, migrations0019 sans dérive, tous lint/format/typage/builds verts.
- CI code06aa402 **47341128227 success**, puis codeTTLde563ca **47341542785 success** : backend/frontend/audit Python et npm désormais bloquants verts. Les anciennes mentions audit informatif restent historiques, ne décrivent plus ce workflow. Aucun nombre distant de tests inventé ; preuve gh run watch --exit-status.
- Avant FR-F09 : recette paquet Termux restic consultée via GitHub (métadonnées seulement), présence de recette constatée, pas compatibilité Android éprouvée ni installation. Demander accord dépendance/outil avant chiffrement : Restic externe optionnel recommandé vs bibliothèque Python cryptography native ; aucun des deux ajouté à ce stade.
- Bilan session2026-11-30, durée approximative20min : phase4 EN COURS ; auth/TOTP/sessions/HTTP/CIaudit/guideVPN livrés, FR-F07 et FR-F09 encore À FAIRE, VPN réel/J5 non validés ; phases5–6 À FAIRE et demande globale non terminée. Fichiers auth/config/database/main/media/security_headers/migration0019/tests ; Dashboard/SessionsPanel/tests ; script prepare_totp.py/env/nginx exemple/workflow/docs/suivi. Pas de nouveau service ni secret/prod/réseau/exportcloud ; TOTP off si politique vide. Risques : provisioning/horloge/récupération locaux, TLS réel non configuré, nouveau chiffrement doit être éprouvé. Prochaines étapes(max5) : 1) accord outil crypto ; 2) sauvegarde chiffrée+restauration ; 3) exposition/écarts et recetteJ5 ; 4) phase5 intégration mock sans toucher hotspot ; 5) phase6 logiciel/i18n/PWA/recettes, terrain final REPORTÉ.

### Session 2026-11-30 — FR-F09 Restic approuvé
- EN COURS avant code : utilisateur choisit explicitement Restic (outil externe optionnel). Autorisation d'implémentation, pas installation/activation téléphone, cloud, réseau ni nouveau daemon. Phase4 reste EN COURS, phases5–6 À FAIRE.
- Lot isolé : outil local d'administration, opérations init/backup/check/restore nommées avec confirmation, repo/mot de passe/workspace privés et distincts, snapshot SQLite cohérent + fichiers .env/config.toml seulement, archive chiffrée par Restic sans secrets en argv/URL/sortie, restauration exclusivement nouvelle destination et validation empreintes/SQLite sans exécuter la config restaurée. Tests fournisseur mock et vrai Restic CI avant preuve ; pas de chiffrement maison ni restauration production implicite.
- FR-F09 implémentation locale ajoutée : backend/app/secure_backup.py, scripts/config_backup.py, tests et docs/SAUVEGARDE_CHIFFREE.md ;17 tests PC simulés réussis,1 test Restic réel ignoré localement (binaire absent), Ruff/mypy53 modules verts. Connexion applicative vérifiée sur clone SQLite restauré par fournisseur simulé, pas preuve crypto.
- Tentative téléchargement Restic GitHub bloquée sur hôte release-assets (EOF) ; ne pas en déduire une panne réseau universelle. CI exige désormais installation et présence de Restic+rsync avant pytest. FR-F09 reste EN COURS avant preuve réelle et validation globale. Aucun binaire/secret/dataset ajouté à Git.

- Validation globale locale du lot490c56f :351 passed/2 skipped (rsync/Restic absents),63,63s,couverture86,45% (5578 instructions/756 manquantes), Ruff112fichiers/mypy53modules verts. CI47346639338 puis47347084076 échouent uniquement test Restic réel, pendant commande restore ; frontend et audit verts. Aucun succès crypto déclaré. Logs distants inaccessibles par redirection hôte non autorisé ; diagnostic CI borné ajouté sans contenu config, identifie les lignes de pile uniquement.
- Correctif0887767 : cible Restic via descripteur du parent + nom final répertoire plutôt que lien FD final ; contrat fake durci pour refuser une cible symlink,17tests+1skip verts. Nouvelle CI attendue, statut EN COURS conservé.

- Preuve finale code0887767 : CI **47347420892 SUCCESS** observée via gh run watch --exit-status ; Restic et rsync réellement requis, test réel backup/check/restauration vert ; frontend lint/types/tests/builds et audits bloquants verts. FR-F09 **FAIT logiciel PC/CI**, Android/ressources/restauration production non validés. Correction cible parent FD confirmée par cette recette. PHO-7 commentaire8ff0f6f5 ajouté, ticket reste EN COURS.
- Bilan session2026-11-30 (date de référence de session), durée approximative15min : phase4 EN COURS ; fichiers secure_backup.py/test_secure_backup.py/config_backup.py/workflow/docs sécurité+sauvegarde/suivi ;351 tests backend locaux réussis,2 skips explicites,86,45% couverture, lint/typage verts et CI réelle finale verte. Écarts/risques : CLI local plutôt qu'interface sensible HTTP, temporaires clairs privés/crash, mêmeUID, limite16snapshots et rétention manuelle, pas preuve Termux/7jours/VPN. Aucun réseau/daemon/production/main modifié. Prochaines étapes(max5) : 1) FR-F07 exposition/alertes ; 2) recette logicielle J5 et réserves matérielles ; 3) phase5 MikroTik mocks sans modification réseau ; 4) phase6 PWA/i18n/docs ; 5) recettes terrain REPORTÉES sans faux succès.

### Session 2026-11-30 — Démo intégrale mock demandée, Vercel autorisé
- EN COURS avant code : nouvelle priorité explicite utilisateur : terminer les parcours en données simulées et déployer pour test sur Vercel. Vérifications physiques téléphone/PC exclues de cette livraison, conservées non validées ; contrôles logiciels lint/types/tests/build maintenus. Aucun NAS/routeur réel, secret, API réelle ou base distante connecté.
- Écart au cahier explicitement demandé : démo statique interactive multi-modules, pas validation opérationnelle ni v1.0 matérielle ; phases5–6 démontrées en simulation ne signifient pas fournisseurs production livrés. Projet Vercel dédié à créer après inventaire vide ; aucun changement réseau local ni offre payante demandé.

- FAIT livraison **démo interactive statique multi-modules**, commit149b974 : vue d'ensemble, monitoring/CSV, services, fichiers/corbeille/restauration, alertes/acquittement, sécurité/exposition/session/snapshots simulés, réseau/voucher/rapport texte, maintenance. Interface responsive, navigation FR/EN principale ; aucun réseau/API exécuté par la démo. État mémoire réinitialisé au rechargement. Ce statut n'affirme pas conformité complète phase5/6/PWA/PDF/production.
- Preuves :67 tests frontend/20fichiers réussis dont5nouveaux tests démo (navigation sans fetch, service, corbeille/restauration, exposition/révocation, langue/acquittement), ESLint/TypeScript/Prettier/build-preview verts ; bundle JS167,82kB/53,75gzip. Backend inchangé, aucun faux rerun matériel.
- Vercel : projet dédié **phonenas-mock-demo**, offre **Hobby** ; intégration GitHub absente (création liée refusée), projet créé sans liaison. Première requête files JSON refusée par validation connecteur, remplacée par un build.sh texte. Build depuis archive publique du commit exact149b974, pas de jeton ni secret. Déploiement **dpl_Bwp1BYyQYkKmMRK4XDYQHWfcsKHH READY/PROMOTED**, build19,566s ; alias **https://phonenas-mock-demo.vercel.app**. Cible Vercel nommée production pour ce projet de démonstration dédié uniquement, pas production NAS. Aucun domaine/DNS personnel modifié.
- Vérification publique fetch_page de l'alias réussie : titre PhoneNAS démonstration isolée et cartes/métriques synthétiques rendues. Protection compte Vercel conservée ; aucun contournement demandé. Source statique ne contient ni backend servi ni données privées. Politique CSP dans preview.html ; en-têtes HTTP supplémentaires du modèle vercel.preview.json non appliqués par le bootstrap courant, pas de prétendue recetteTLS/J5.
- Bilan session2026-11-30, durée approximative15min : démo mock livrée et déployée ; fichiers frontend/src/preview/{Demo.tsx,Demo.test.tsx,main.tsx}, docs/DEMO_MOCK.md, SUIVI ; projet Vercel créé et commentaire LinearPHO-7c18253dd. Risques/écarts : simulation UI distincte des fournisseurs production, pas persistance/multiutilisateur/auth réelle/PWAoffline, rapport texte pas PDF, traductions partielles des données. Les vérifications physiques ne bloquent plus cette livraison, elles ne sont ni effectuées ni réussies. Prochaines étapes(max5) : 1) test utilisateur via lien ; 2) corriger les retours UI ; 3) étendre les scénarios mock demandés ; 4) PWA/i18n complète si reprise du cahier intégral ; 5) fournisseurs réels uniquement si nouvelle demande explicite.

### Session 2026-11-30 — Refonte Fichiers inspirée des principes BeDrive
- EN COURS avant code, accord utilisateur « lancer » : navigation latérale, vrais dossiers synthétiques, grille/liste, recherche/tri/filtres, sélection multiple, aperçu et partage en fenêtres, renommage/déplacement/corbeille en mémoire. Sans copie de marque/code/assets BeDrive ; aucune session externe ni donnée personnelle. Mise à jour Vercel prévue après tests logiciels ; aucun contrôle physique requis.
- Refonte mock codée : FileWorkspace.tsx séparé, vrais parents/enfants, emplacements/récents/favoris/partagés/corbeille, grille/liste, filtres/tri, sélection multiple, menus, aperçu texte/image SVG locale, renommage/déplacement validés, partage/révocation fictifs, transferts synthétiques et purge confirmée. État en mémoire préservé entre rubriques, sans API ni nouvelle dépendance.
- Validation complète frontend : **73 tests/21fichiers réussis**, dont6nouveaux scénarios explorateur et5démo ; ESLint/TS/Prettier/deux builds verts. Bundle démo189,41kB/59,49gzip, CSS17,01kB/4,00gzip. Tests navigation, absence fetch, noms/collisions, move/self, modal, partage/révocation, purge confirmée. Premier test existant ajusté aux nouveaux menus ; erreur sélecteur Corbeille dupliqué corrigée, pas de test ignoré. Backend inchangé, aucun rerun physique prétendu. Déploiement en attente avant FAIT livraison.
- **FAIT démo déployée**, pas fournisseurs réels : code c31f786, Vercel **dpl_JCw7WYVp2nSPYSDQDoP1FpjkNJZc READY/PROMOTED**, build19,527s, offreHobby. Alias https://phonenas-mock-demo.vercel.app récupéré publiquement : nouvelles chaînes Mon stockage/Nouveau dossier et entrées synthétiques présentes. Pas de test navigateur humain revendiqué. Alias personnalisé supplémentaire renvoyé par Vercel comme configuration existante, aucune commande d'ajout domaine/DNS exécutée.
- Bilan session2026-11-30, durée approximative10min : refonte explorateur démo inspirée de principes BeDrive, fichiers Demo/son test + nouveau FileWorkspace/6tests/docs/suivi ;73tests frontend et lint/types/format/deux builds verts. PR1 et LinearPHO-7 commentaire8de30cbf actualisés, main inchangée. Risques/écarts : mémoire locale uniquement, pas upload réel, durée partage purement visuelle/aucun lien public, pas prévisualisation Office/PDF, contrôle accessibilité navigateur non effectué. Prochaines étapes(max5) : 1) tester Fichiers via URL ; 2) retours responsive/ergonomie ; 3) scénarios mock supplémentaires si demandés ; 4) accès fournisseurs réels hors périmètre ; 5) maintenir séparation démo/production.

### Session 2026-11-30 — Responsive mobile et structure de pages
- EN COURS avant code : demande utilisateur améliorer menus/mobile et séparer les fichiers/pages. Refactorisation démo sans nouveau fournisseur : pages dédiées, hooks état, composants navigation/fichiers/dialogues ; menu mobile repliable et accessible, actions tactiles, débordements/hauteurs mobiles. Tests logiciels et redéploiement démo prévus ; aucune donnée réelle ni vérification physique demandée.
- Refactorisation réalisée : Demo.tsx réduit à l'assemblage (~90lignes),7composants pages séparés ; useDemoState/navigation ; ancien FileWorkspace936lignes découpé en files/{FileWorkspace,FileCard,FileDialog,useFileWorkspace,data,styles}, Overlay partagé et Sidebar adaptatif. État fichiers préservé entre rubriques, backend/fournisseurs inchangés.
- Responsive : tiroir navigation mobile avec fermeture sélection/Échap/fond et changement breakpoint ; menus actions en portal/fenêtre basse, sélecteur emplacements compact, recherche mobile pleine largeur, filtres/actions repliables, touches44px, inputs16px, dvh/safe-area et focus visible. Overlay : scroll lock/restauration, boucle Tab/focus et app inert. Aucun test physique ni preuve pixel/navigateur revendiqué ; tests DOM uniquement comme périmètre demandé.
- Validation complète **78 tests frontend/22fichiers verts** en24,11s dont5nouveaux contrats menus/mobile +16tests démo au total ; ESLint/TS/Prettier/deux builds verts. JSdémo195,93kB/61,77gzip, CSS18,28kB/4,41gzip. Backend inchangé, pas de faux rerun. Documentation architecture/recette mobile mise à jour. Déploiement en attente avant clôture livraison.
- **FAIT livraison démo responsive/structure** : code218d44c ; Vercel **dpl_FCwd7hCn4srXXDPyVXg8otyyff28 READY/PROMOTED**, build20,701s, alias https://phonenas-mock-demo.vercel.app assigné. Récupération publique alias réussie : nouveau texte PhoneNAS DEMO Menu et données synthétiques présents. URL immuable du déploiement protégée par login Vercel, protection non contournée ; utiliser alias public. Aucun domaine/DNS ajouté, alias personnalisé préexistant conservé automatiquement.
- Bilan session2026-11-30, durée approximative15min : structure7pages/hooks/composants et menus mobile livrés ; Demo78lignes, FileWorkspace298lignes au lieu936 ;78tests frontend et lint/types/format/deux builds verts. Documentation architecture/recette mobile, PR1 et LinearPHO-7 mis à jour. Backend/secret/réseau réel inchangés, pas de test physique ni visuel navigateur prétendu. Risques : responsive à confirmer visuellement par utilisateur, mock mémoire uniquement, pas PWA/offline/fournisseur opérationnel ajouté. Prochaines étapes(max5) : 1) essayer Menu/Fichiers sur mobile via alias ; 2) retours de débordement et ergonomie ; 3) ajuster selon captures utilisateur ; 4) étendre scénarios mock demandés ; 5) garder fournisseurs réels distincts.

### Session 2026-11-30 — Suite recommandée démo : langues, PDF et PWA
- EN COURS avant code, utilisateur demande poursuivre les étapes recommandées : traductions données/messages, aperçu PDF et rapport PDF fictif/e-mail simulé, PWA installable/hors-ligne limité, recette finale. Aucun fournisseur réel ni vérification physique. Nouvelle dépendance lourde non ajoutée ; PDF synthétique borné généré localement.
- Index Git local revenu au commit initial alors que fichiers présents : fetch puis comparaison octet par octet de tous les fichiers suivis distantsa9c88eb, Differences:[] ; reset mixed vers cette même branche distante seulement après concordance, aucun fichier utilisateur écrasé.
- FR/EN complété sur données prédéfinies/événements/alertes/noms/units/dates/profils, catalogue régénérable npm run i18n:demo ; noms utilisateur conservés, locale non persistante. Ajout de PDF synthétique borné d'une page avec aperçu natif + alternative texte, rapport Réseau et parcours e-mail fixe demo@example.invalid explicitement simulé, sans serveur/transport réel.
- PWA démo ajoutée : manifeste/icônes PNG192/512/index/worker build-only, cache fermé9ressources statiques versionnées, hors-ligne après premier précache réussi, prompt installation navigateur et mise à jour volontaire. API/partages/mutations/origines externes/query/PDFBlob exclus. CSP démo explicitement élargie à self pour worker/manifest/connect et object blob pour PDF ; pas hôte externe ni usage sur origine NAS réelle. Nettoyage cache limité au préfixe propre. Aucun nouveau runtime ; @types/node ajouté uniquement dev pour typer les tests VM/plugin, npm audit0avis. Outillage pypdf installé uniquement cache locale ignorée, aucune installation téléphone/dépendance backend.
- Validation logicielle : **89 tests frontend/24fichiers verts** en20,62s ; ESLint/TS/Prettier/deux builds/check:demo/audit verts. JSdémo216,48kB/67,62gzip, CSS18,49kB/4,45gzip ; check:demo valide9ressources, manifeste/icônes/CSP, ajouté CI bloquante. pypdf strict vérifie1page et texte du vrai PDF généré ; aucune preuve de rendu natif navigateur. Tests VM exécutent code worker : cache hors ligne, exclusions, erreurs/login, nettoyage préfixe, skipWaiting sur message explicite. Installation/hors-ligne physiques non testés et non requis ; demande reste démo, pas clôture opérationnelle phases4–6.
- Déploiement final **5c3e6ff / dpl_AAztSrTwSpnG1jvNXqYh1c1JAQX5 READY/PROMOTED**, build19,831s, offreHobby/projet démo existant ; alias https://phonenas-mock-demo.vercel.app assigné, page/manifeste/worker récupérés avec succès (filtre PDF, PWA, manifeste/icônes/static cache). Aucun domaine/DNS/secret/réseau réel modifié ; nouvel affichage traduit/PDF/PWA ne vaut pas backend opérationnel.
- CI47370467626 initialement encore backend in_progress après watch180s expiré (frontend/audit déjà success), puis contrôle explicite final **SUCCESS** tous jobs backend/frontend/audit ; pas de nouvel échec caché ni numéro de tests distants inventé. Commentaire LinearPHO-7 initial36283b8f conservé, complément final à ajouter ; PR1 actualisée. Lecture PDF stricte pypdf1page et artefacts statiques validés, pas de prétendue installation/rendu Android/iOS.
- **FAIT logiciel/démo pour les étapes recommandées** : FR/EN données/messages, PDF/aperçu/e-mail fictif, PWA/cache limité et recette automatisée/documentation. Projet opérationnel phases4–6 garde ses réserves, vérifications physiques hors périmètre explicite. README et DEMO_MOCK précisent rollback SW, limites et accès.
- Bilan session2026-11-30, durée approximative25min : fichiers preview composantsPDF/rapports/PWA, générateurPDF, plugin worker/manifeste/icônes, traductions/catalogue/script, typesNode dev/lock, workflow check:demo, tests/docs/suivi/README.89tests frontend locaux/24fichiers, lint/types/format/builds/check/audit0avis et CI globale verts ; JS216,48kB/67,62gzip. Risques : installation/lecteurPDF natif dépendants navigateur, cache évictable, état/locale mémoire réinitialisés, pas de données réelles. Prochaines étapes(max5) : 1) ouvrir alias et appliquer update si proposée ; 2) tester PDF dans Documents et Réseau ; 3) choisir FR/EN et installer si navigateur propose ; 4) transmettre retours visuels ; 5) fournisseurs réels uniquement sur demande distincte.

### Session 2026-11-30 — Poursuite démo réseau/hotspot
- EN COURS avant code : après suite recommandée livrée, poursuivre les parcours mock encore sommaires du module Réseau : sessions consultables/recherche, abonnés, vouchers à durée/profil, actions confirmées et états réels en mémoire (pas simples notifications). Aucun compte/API/routeur réel ni changement réseau ; conserver l'état entre rubriques et déployer démo après tests.
- Lot réseau mock implémenté : network/useHotspot.ts et HotspotPanel.tsx, onglets clavier/recherche/filtres,8sessions+3abonnés synthétiques, déconnexion confirmée, vouchers créés/profils/durées fermés/révocation, alias demo-* validés/uniques et désactivation liée aux sessions, exportCSV état courant. Maximum20vouchers/20abonnés ; codes déterministes sans accès réel, durées illustratives sans expiry automatique. NetworkPage reste monté entre rubriques. RapportsPDF fixes explicitement distingués du CSV état courant ; aucun fournisseur réseau/backend ajouté.
- Validation **95tests frontend/25fichiers verts** en23,02s dont6nouveaux tests réseau (absencefetch, confirmations/cancel, vouchers, alias/cascade, clavier/recherche, limite20/persistance) ; ESLint/TS/Prettier/deux builds/check:demo/audit0avis verts. JSdémo231,71kB/72,24gzip, CSS18,66kB/4,49gzip. Aucun test physique ni backend rerun local prétendu. Déploiement à suivre avant FAIT.
- **FAIT livraison démo hotspot** : eaaf57c / Vercel **dpl_6gV3q9pmCFXoudsBaeHJZUWSYmES READY/PROMOTED**, build19,620s, alias habituel assigné. Fetch public avec query de recette (navigation non cachée) confirme Hotspot bac à sable/8sessions/3abonnés et exportCSV ; appliquer updatePWA si proposée, utiliser racine sans query pour offline. Aucun domaine/DNS/réseau réel touché. CI47372770917 encore en cours au contrôle (audit success, frontend/backend in_progress) ; aucune réussite globale inventée.
- Bilan session2026-11-30, durée approximative10min : nouveau sous-module network/hook+UI/6tests, NetworkPage et catalogueFR/EN/docs/suivi, PR1 et LinearPHO-7 actualisés.95tests locaux/25fichiers, lint/types/format/builds/checkPWA/audit0avis verts, déploiement prêt ; backend/main inchangés. Risques : simulation mémoire sans credential ni expiration réelle, rapport PDF fixe, état réinitialisé au reload, rendu mobile/routeur physique non prouvés comme convenu. Prochaines étapes(max5) : 1) tester Réseau/onglets puis updatePWA ; 2) retours ergonomiques ; 3) approfondir maintenance/planification mock si poursuite ; 4) suivre CI sans prétendre résultat anticipé ; 5) fournisseurs réels hors périmètre.

### Session 2026-11-30 — Maintenance et planification mock
- EN COURS : checkout revenu au commit source26c4a51, fichiers de livraison présents. Comparaison octet par octet de tous les fichiers distants : aucune différence ; réassociation index/HEAD à origin/arena/d03b1620-phonenas sans écraser de fichier. Même branche, aucun changement main.
- Prochain lot : tâches de maintenance configurables, activation/désactivation, exécution manuelle confirmée et historique simulé borné. Aucun ordonnanceur, suppression réelle, commande shell, fournisseur ou nouvelle dépendance.
- Implémenté : TaskPlanner.tsx avec ajout type/horaire quotidien validé et sans doublon, limite10tâches, pause/reprise, retrait et simulation manuelle confirmés, historique borné10réussites synthétiques ; MaintenancePage reste monté entre rubriques. FR/EN, zéro nouvelle dépendance ni ordonnanceur/commande/suppression réelle.4tests ajoutés confirmations/cancel/historique/validation/pause/persistance/langue/absencefetch.
- Validation locale **99tests/26fichiers réussis**21,77s, lint/typecheck/format/builds/check:demo/audit0vulnérabilité ; bundle démo239,85kB/74,34gzip. npm ci nécessaire car node_modules absent après restauration ; lockfile inchangé. CI du lot hotspot précédent47372770917 désormais SUCCESS (réserve historique levée). Lot planification en attente du déploiement avant clôture.
- **FAIT logiciel démo planification** : code196a94b, Vercel **dpl_A87XpvhDCJmaXH91vrhYrjwbA5ry READY/PROMOTED**,19,700s, alias habituel assigné ; fetch public de recette confirme panneau maintenance/tâches/03:00/historique initial. **CI47385071463 SUCCESS** après attente explicite, aucune validation physique déduite. Dernier bundle après garde type whitelist239,89kB/74,37gzip ; tests ciblés relancés avec succès après cette garde et nettoyage JSX.
- Bilan2026-11-30, durée approximative10min : TaskPlanner+4tests, MaintenancePage, traductions, docs/suivi et PR1 ;99tests complets réussis, contrôles logiciels verts et CI verte, zéro dépendance ajoutée. Réserves : pas de scheduler réel, historique purement synthétique/mémoire, aucune sauvegarde/optimisation effective, matériel toujours REPORTÉ/E08 BLOQUÉ, phases opérationnelles non clôturées. Prochaines étapes(max5) : 1) appliquer updatePWA ; 2) tester Maintenance→Planifier/Simuler/Retirer ; 3) retours UI ; 4) approfondir nettoyage/diagnostic mock ; 5) réel uniquement sur demande distincte.

### Session 2026-11-30 — Audit des manques demandé
- EN COURS avant modifications : audit de la démo contre modulesA–H du cahier, séparation des manques mock et backend/opérationnel, sans vérifications physiques. Ajouter le diagnostic mock manquant(H04) avec copie locale sûre et secours, corriger accès clavier et borner notifications. Aucun nouveau fournisseur/dépendance ou réseau réel. Rapport détaillé et priorités à livrer ; pas de conformité globale revendiquée.
- FAIT audit de code : docs/AUDIT_DEMO.md fournit matriceA–H, priorités et séparation mock/backend/matériel. Écarts majeurs toujours non faits : garde maintenance globale, nettoyage structuré, règles/filtrage/résolution alertes, paramètres/thème clair/import-export, logs détaillés. Pas de conformitéWCAG ou application finie revendiquée.
- Implémenté diagnostic mock dans Maintenance(H04 PARTIEL : dépendances réelles inconnues), JSON à champs fixes sans URL/IP/UA/identifiant/texte saisi, copie avec secours texte/téléchargement ; lien clavier Aller au contenu focalisable, historique alertes borné50. Aucun backend/fournisseur/dépendance nouveau.4tests ajoutés copie/refus/schema/focus/borne50.
- Validation locale **103tests/27fichiers réussis**22,19s, lint sans avertissement/types/format/deux builds/check:demo/audit0vulnérabilité verts ; JS244,07kB/75,70gzip, CSS19,33kB/4,65gzip. Déploiement en attente avant clôture livraison ; pas de test physique.
- Anomalie découverte pendant audit : CI47386959970 échoue backend(Pytest), frontend/audit verts. Reproduction locale fraîche réussie : FastAPI0.165.1 appelle opentelemetry-api1.46.0 avec une signature supprimée (`get_logger`3arguments positionnels). Échec en middleware sur login, pas preuve d'une régression auth métier. EN COURS correctif de compatibilité ciblé : borner la dépendance déjà transitive opentelemetry-api à>=1.44,<1.46, sans SDK/exporteur ni télémétrie distante ajouté. Revalider tests/sécurité avant clôture.
- Correctif dépendance validé localement :351passed/2skipped(fournisseurs externes absents),86,45%couverture en53,34s ; Ruff/format/mypy verts. Borne de compatibilité opentelemetry-api>=1.44,<1.46 dans pyproject, aucune logique backend modifiée ni SDK/exporteur ajouté. AuditPython initial révèle outils pip/setuptools locaux anciens ; alignement environnement sur CI(pip>=26.2,setuptools>=84.1), puis audit sans vulnérabilité connue. Aucun paquet/service installé sur téléphone.
- Vercel du lot frontend **dpl_GwUt83xAXo6WnjgYb8NTvvhHET9Y READY/PROMOTED**, commitd0c99f6,19,561s, alias habituel assigné. Démo statique indépendante du correctif Python ; pas besoin de nouveau déploiement Vercel pour borne backend seule. CI du correctif à suivre ; ne pas revendiquer succès global avant preuve.
- **FAIT audit et corrections ciblées, réserve de CI levée** : CI47387799793 SUCCESS après correctif8b79068 et attente explicite. Démo d0c99f6 Vercel READY/PROMOTED, page récupérée : diagnostic et skip-link servis. Audit/corrections ne clôturent pas les autres exigences ; celles-ci restent explicites dans docs/AUDIT_DEMO.md.
- Bilan2026-11-30, durée approximative15min : auditA–H et backlog, DiagnosticPanel/diagnostic.ts/4tests, Demo/Alerts/Maintenance/traductions/docs/suivi et borneAPItransitive Python.103tests frontend verts ;351backend pass/2skip86,45%, lint/types/format/builds/checkPWA/audits verts, CI finale verte. Risques : plage transitive à réexaminer lors de mise à jourFastAPI, besoinsP1 encore présents, diagnostic mock non sondage réel, aucune recette matérielle. Prochaines étapes(max5) : 1) garde maintenance globale/nettoyage ; 2) règles/filtrage/résolution alertes ; 3) Paramètres/thème clair/import-export ; 4) services/logs/monitoring ; 5) recette transverse accessibilité et rapports.

### Session2026-11-30 — Maintenance globale et nettoyage mock
- EN COURS : checkout/index revenu au commit source mais fichiers livrés présents ; comparaison distante octet par octet sans différence puis réassociation index/HEAD à la même branche, sans écraser les fichiers. Lot : bannière globale et garde opérations lourdes mock(backups/optimisation/planificateur/nettoyage), aperçu nettoyage à catégories fixes, sélection bornée et confirmation annulable, résultat en mémoire uniquement. Aucun fichier réel, commande, service ou réseau modifié.
- Implémenté : CleanupPanel(3catégories fermées/44fichiers/124Mo fictifs), sélection sans défaut, compteurs, confirmation/cancel, résultat et inventaire réduit/vide persistant en mémoire ; aucun FS/API réel. Maintenance : bannière transversale et sortie, garde runHeavy modèle services/snapshots/restore/optimisation + prop blocked même état TaskPlanner/Cleanup revérifiée à confirmation. Contrôles désactivés et aperçu/export/consultation disponibles ; snapshots bornés20. NAS/hotspot hors garde explicite, pas de verrou système/universel revendiqué. C01mock réalisé, C08mock renforcé mais C02/C05 et conformité réelle restent partiels.
- Validation **108tests frontend/28fichiers verts**33,56s (5nouveaux tests sélection/cancel/absencefetch, changementgarde confirmationouverte nettoyage+tâche, bannière/guards intermodules et inventairevide/persistance). ESLint/TS/Prettier/deuxbuilds/check:demo/audit0vulnérabilité verts ; JS251,61kB/77,86gzip CSS19,51kB/4,68gzip. Backend/dépendances inchangés ; déploiement/CI à suivre avant clôture.
- **FAIT livraison démo maintenance/nettoyage** : codee72bc87, CI47398455858 SUCCESS après attente explicite. Vercel **dpl_HvSJKZ1nk5GnkkqDiqiC7feVTym1 READY/PROMOTED**,23,037s, alias habituel assigné ; fetch public de recette confirme nouveau panneau Nettoyage/aperçu/inventaire prédéfini. Aucun critère physique ou protection système réelle validé ; main/backend inchangés.
- Bilan2026-11-30, durée approximative12min : CleanupPanel+5tests, garde modèle, bannièreDemo, Maintenance/Services/Sécurité/TaskPlanner, catalogueFR/EN/docs/suivi/PR1.108tests frontend réussis et lint/types/format/builds/checkPWA/audit verts, CIglobale verte, aucun nouveau runtime. Risques : état mémoire reset reload, catégories fixes sans scan ni suppression, optimisation toujours notification, NAS/hotspot hors garde explicite, C02rétention et C08opérationnel non terminés. Prochaines étapes(max5) : 1) appliquer updatePWA ; 2) tester aperçu/sélection/annulation/confirmation et garde maintenance ; 3) règles/résolution/filtres alertes ; 4) Paramètres/thème clair/import-export ; 5) détails services/monitoring.

### Session2026-11-30 — Règles et cycle de vie des alertes mock
- EN COURS avant code : restauration index/HEAD sur branche distante après comparaison octet par octet sans différence(checkout revenu26c4a51, fichiers livrés conservés). Lot : règles à métrique/opérateur/seuil/durée validés, sévérité, test manuel explicite et prévention doublon d'épisode ; filtres et résolution/acquittement. Aucun moteur temps réel/canal/provider/réseau/secret ajouté. États bornés mémoire et FR/EN, tests puis déploiement.
- Implémenté : alertes typées IDstable/sévérité/résolution/ruleId, filtres combinés/recherche/compteur/étatvide ; RulesPanel ajout/pause/reprise et évaluateur pur à listesfermées(CPU/température/stockage, ≥/≤, seuil borné, durée entière0–3600, sévérité), limite10règles/sansdoublon, historique50 conservé. Testscénario manuel, pas de capteur/timer, prévention épisode nonrésolu doublonné, retour normal/pause résout. Acquitter conserve épisode ouvert ; résolution manuelle autorise nouvelle alerte. Aucun canal/provider réel, maintenance n'interdit pas cette évaluation légère locale. Pas cooldown/hystérésis/DND, édition/suppressionrègle, D04 reste PARTIELmock.
- Validation **114tests frontend/29fichiers verts**39,34s dont6nouveaux tests(bornes/seuil/durée, formulaire/doublon/persistance, scénario/résolution/dédoublonnage/absencefetch, filtres/IDs, pause/langue). Lint/TS/format/deuxbuilds/check:demo/audit0vulnérabilité verts ; JS266,03kB/82,01gzip CSS19,56kB/4,69gzip. Backend/dépendances inchangés. Déploiement/CI à suivre avant clôture livraison.
- **FAIT livraison alertes mock de ce lot** : code04ec409, **CI47493649097 SUCCESS** après attente explicite ; Vercel **dpl_3pbZLAWj8Z6TeaAEZzkwFJW7u52L READY/PROMOTED**,20,315s, alias habituel assigné. Fetch public recette confirme règle initiale température/seuil/durée, filtres/sévérité/résolution servis. Backend/main inchangés ; pas de preuve physique ou notification réelle déduite.
- Bilan2026-11-30, durée approximative12min : sous-module alerts/évaluateur/RulesPanel/6tests, AlertsPage, hook typé/traductions/docs/suivi/PR1.114tests frontend verts et lint/types/format/builds/checkPWA/audit verts ; CIglobale verte. Risques : scénarios déclaratifs non tempsréel, pas cooldown/hystérésis/DND/édition/suppressionrègles, éviction historique50 et reset reload, identifiants métriques techniques non traduits. Prochaines étapes(max5) : 1) appliquer updatePWA ; 2) tester Alertes→Ajouter/Tester/Acquitter/Résoudre et filtres ; 3) Paramètres/thème clair/import-export sûr ; 4) détails services/monitoring ; 5) recette transverse permissions/accessibilité/rapports.

### Session2026-11-30 — Paramètres et configuration mock
- EN COURS : index/HEAD revenu au commit source, réassociation même branche distante après comparaison octet par octet sans différence, sans écraser fichier. Lot : page Paramètres séparée, thème clair/sombre scoped démo et overlays, langue/intervalle et préférences canaux fictifs ; export/importJSON versionné borné et listesfermées, prévisualisation/confirmation avant application. Aucun secret/adresse personnelle/URL ou fournisseur réel ; état mémoire, aucune nouvelle dépendance.
- Implémenté : SettingsPage séparée+navigation9rubriques, configJSONv1 à6champs exacts/version/types/listesfermées(canaux uniques), limite4096octets prélecture+texteUTF8, aperçu/confirmation/cancel et erreur générique, invalidation lectures périmées/reset ; export local sans secret/donnéesmétier, reset confirmé préférences uniquement. Langue synchronisée header/paramètres/import, paletteclair/sombre scoped app+overlays, intervalle5/10/30/60s remplace timer graphe. Rétention1/7/30j et canaux sans adresse/clé restent illustratifs, pas purge/transport ; historique50inchangé. Aucun backend/runtime dépendance nouveau ; pas de persistance ni importconfigproduction.
- Validation **120tests frontend/30fichiers verts**42,29s dont6nouveaux tests(schema/rejets/sécurité, preview/cancel/apply, tropgros/invalide, thème/overlay/reset et timer noncumulé). ESLint/TS/Prettier/deuxbuilds/check:demo/audit0vulnérabilité verts ; JS277,61kB/85,18gzip CSS20,73kB/4,90gzip. WCAGAA/rendu visuel physique exhaustif non prouvés. Déploiement/CI à suivre avant clôture.
- **FAIT livraison Paramètres mock bornés** : code3001915, **CI47518292240 SUCCESS** après attente explicite ; Vercel **dpl_djAXKtsP3XBYgxYamcb3wCm83eE1 READY/PROMOTED**,22,136s, alias habituel assigné. Fetch public confirme paramètres/thème/langue/intervalle/rétention/canaux/export-import servis ; pas de preuve visuelle exhaustive par ce fetch. Backend/main inchangés.
- Bilan2026-11-30, durée approximative12min : SettingsPage+schema+6tests, navigation/Sidebar/Demo/hook/CSSpalette/catalogue/docs/suivi/PR1 ;120tests frontend verts et lint/types/format/builds/checkPWA/audit verts, CIglobale verte. Risques : préférences mémoire reset reload, rétention/canaux illustratifs sans purge/envoi, thème sans auditWCAGAA exhaustif, import uniquement6champspréférences pas configproduction. Prochaines étapes(max5) : 1) appliquer updatePWA ; 2) tester Paramètres→Clair/export/import/annuler/confirmer ; 3) détails services/logs/ports ; 4) distinguer Monitoring et Vue d'ensemble ; 5) rapport dynamique et recette transversale.

### Session2026-11-30 — Détails des services mock
- EN COURS : checkout réassocié à même branche distante après comparaison octet par octet sans différence(index revenu26c4a51, fichiers livrés conservés). Lot : détails par service PID/durée illustratifs, logs filtrables bornés/export local et ports associés ; restart simulé modifie état de scénario ; maintenance bloque mutations. Aucun OS/proc/log réel, commande ou connexion réseau, aucune dépendance nouvelle.
- Implémenté : services/data.ts listefermée et ServicesPage monté en continu, détailsPID/durée illustratifs, start/restart génération/PID nouveau et durée0, stop sansPID/durée/ports ; mutation garde runHeavy maintenue. Modale troisvues, logs traduits/fermés/ordonnés bornés50parservice, filtres niveau+texte/compteur/vide, exempleERROR sans panne réelle, export.log filtré et revocationBlobURL. Ports associés prédéfinis192.0.2.20 TCP8000API/TCP443nginx et batchsansport. Aucun sv/OS/proc/commande/provider/réseau, aucune dépendance/backend changé.
- Validation **125tests frontend/31fichiers verts**46,14s dont5nouveaux tests(listefermée/ports/absencefetch, mutations/persistance, filtres/vide/borne50, export+revocation, batch/langue). Lint/TS/format/deuxbuilds/check:demo/audit0vulnérabilité verts ; JS286,99kB/88,32gzip CSS20,73kB/4,90gzip. Tests ajustés après première recette : sélecteur Logs limité modale, boucle tests borne50 optimisée sans multiplier requêtesDOM et wording notice compatible ; aucun masquage de timeout ou suppression test. Déploiement/CI à suivre.
- **FAIT livraison services mock** : code1c1bfec, **CI47525635440 SUCCESS** après attente explicite ; Vercel **dpl_3ZLV3ycNgu7HqPjR9YiFM7bCupnt READY/PROMOTED**,22,293s, alias habituel assigné. Fetch public confirme listefermée/PID/durées/détails/logs servis ; contrôles fonctionnels prouvés par testsDOM, pas par ce fetch. Backend/main inchangés.
- Bilan2026-11-30, durée approximative12min : ServicesPage refondu, services/data+5tests, catalogueFR/EN/docs/suivi/PR1 ;125tests frontend et lint/types/format/builds/checkPWA/audit verts, CIglobale verte. Risques : PID/durée/ports prédéfinis, logs légers sans tailréel/timestampOS, pas healthchecks/autorepair, reset reload, aucune recettevisuellephysique/OS déduite. Prochaines étapes(max5) : 1) appliquer updatePWA ; 2) tester Services→Détails/Logs/Ports, filtres/export et restart ; 3) distinguer Monitoring/Vueensemble ; 4) rapport dynamique donnéesmock ; 5) recette transverse permissions/accessibilité.

### Session2026-11-30 — Monitoring distinct et exploration mock
- EN COURS avant code : index/HEAD réassocié à même branche distante après comparaison octet par octet sans différence(checkout revenu26c4a51, fichiers conservés). Lot Monitoring séparé de la synthèse : métriques/périodes/données synthétiques déterministes, zoom borné, tableau alternatif et CSV même sélection ; scénarios indisponibles explicites. Aucun capteur/OS/API/provider/collecte réelle, aucune nouvelle dépendance. Rapportsdynamiques restent lot ultérieur distinct.
- Implémenté : MonitoringPage séparé+monitoring/series.ts, sixmétriques/quatrepériodes/48points déterministes, zoom12/24/48+sliderborné/clamp, statistiques/tableaualternatif/CSV même sélection ; températurelacunes et scénario toutindisponible sans zéro ni raccordcourbe aux trous. Synthèse garde cartes/santé/activité/illustrationCPU, lien vers Monitoring au lieu périodes décoratives ; étatpériodeobsolète retiré du modèle. Pas capteur/API/dateactuelle, tempsrelatifsT0 et indépendance des autres simulations explicites. Aucune dépendance/backend ajouté.
- Validation **130tests frontend/32fichiers verts**48,44s dont5nouveaux tests(déterminisme/bornes/périodes, stats/gaps/CSV, distinction/absencefetch, zoom/clamp/tableau/persistance, indisponible/langue). ESLint/TS/Prettier/deuxbuilds/check:demo/audit0vulnérabilité verts ; JS298,10kB/92,15gzip CSS20,79kB/4,91gzip. Rapportsdynamiques encore non réalisés, pas de recettephysique/WCAGAAglobale déduite. Déploiement/CI à suivre.
- **FAIT livraison Monitoring mock distinct** : code74fc181, **CI47536638121 SUCCESS** après attente explicite ; Vercel **dpl_9X8hvTSAHQEzrSgpPfKvxPqkLNL5 READY/PROMOTED**,19,956s, alias habituel assigné. Fetch public confirme exploration/sixmétriques/périodes/zoom/stats/CSV et lien synthèse servis ; interactions et gapspoints prouvés par testslogiciels, pas ce fetch. Backend/main inchangés.
- Bilan2026-11-30, durée approximative12min : MonitoringPage+series+5tests, Overview/Demo/hook/catalogue/docs/suivi/PR1 ;130tests frontend verts et lint/types/format/builds/checkPWA/audit verts, CIglobale verte. Risques : séries synthétiques fixes indépendantes cartes/alertes, pas agrégation/collecte ni exhaustivitéA01–12, rendu/WCAGAAphysique non prouvés. Prochaines étapes(max5) : 1) appliquer updatePWA ; 2) tester Monitoring métrique/période/zoom/tableau/CSV et lacunes ; 3) rapport dynamique instantané donnéesmock ; 4) recette transverse permissions/accessibilité ; 5) actualiser audit manques restant sans clôture opérationnelle abusive.

### Session2026-11-30 — Rapport dynamique par instantané mock
- EN COURS : checkout réassocié à même branche distante après comparaison octet par octet sans différence(index revenu26c4a51, fichiers conservés). Lot : instantané explicite compteursmock services/alertes/snapshots/hotspot et tendances synthétiques, même source figée aperçu/PDF/e-mail fictif ; actualisation volontaire. Exclure noms saisis/fichiers/événements/identifiants/secret, pas de vraie collecte hebdomadaire ni envoi/réseau. Backend/dépendances inchangés.
- Implémenté : reports/snapshot.ts capturefermée/copiefigée, agrégatscourants services/alertes/backups/maintenance/hotspot partagés via useHotspotunique NetworkPage/HotspotWorkspace ; ReportsPanel#révision initiale au chargement, sourcepérimée signalée, refresh explicite, même snapshot aperçu/PDF/JSON/e-mail. Tendances CPUmoyenne/variationpoint% et températuremoyenne sériesMonitoring7j48points, indépendantes zoom ; compteurs session nonincidentshebdomadaires explicites. PdfPreview accepte lignesnomfourni, Documents conserve exemplefixe. Aucun titre/nom saisi/alias/événement/fichier/IP/secret exporté, juste agrégats ; aucune nouvelle dépendance/backend.
- Validation **135tests frontend/33fichiers verts**42,03s dont5nouveaux tests(capturefermée, PDFbornéFR/EN, gel/refresh/persistance, compteursintermodules, e-mailsansfetch), anciens testsPDF adaptés à source dynamique sans enlever preuvePDFfixeDocuments. Lint/TS/format/deuxbuilds/check:demo/audit0vulnérabilité verts ; JS306,71kB/94,97gzip CSS20,79kB/4,91gzip. PDFgénéré réellement puis parsingpypdfstrict1page/nonchiffré/compteursservices1/3hotspot7/8snapshot#2OK ; outilPythonlocal.cacheignoré, pasruntimelivré ni renduPDFphysique prétendu. Déploiement/CI à suivre.
- **FAIT livraison rapportdynamique mock** : codee2ed881, **CI47542613488 SUCCESS** après attente explicite ; Vercel **dpl_FiKCnnwZmUXf1zF1ZxxjNCw8ajbv READY/PROMOTED**,23,272s, alias habituel assigné. Fetch public confirme rapportinstantané#1/compteurs2sur3et8sur8/refresh/JSON/PDF/e-mail servis. Fonctionnement intermodules et PDFdynamique prouvés tests/parseur, pas renduphysique. Backend/main inchangés.
- Bilan2026-11-30, durée approximative12min : reports/snapshot+5tests, ReportsPanel/PdfPreview/NetworkPage/HotspotWorkspace/Completiontests/catalogue/README/docs/suivi/PR1 ;135tests frontend verts et lint/types/format/builds/checkPWA/audit verts, CIglobale verte. Risques : snapshot mémoire initial auchargement puis refreshvolontaire, tendancesfixesT0 nonhistorique réel, PDFASCII borné1page, pas collecte/planning/envoiautomatique, Documentsfixe distinct. Prochaines étapes(max5) : 1) appliquer updatePWA ; 2) modifier compteurs puis Réseau→actualiser/aperçu/JSON/PDF/e-mailsimulé ; 3) recette transverse permissionssimulées/accessibilité ; 4) revoir inventaire restant mocks superficiels ; 5) aucun fournisseur réel sans demande distincte.

### Session2026-11-30 — Demande « tout » : programme complet d'améliorations
- EN COURS global : traiter toute la liste d'améliorations en lots vérifiables, sans déclarer l'ensemble fini après un lot. Ordre : rôlesmock/recette transversale, accessibilité/erreurs, alertes avancées, maintenance/services/fichiers/monitoring/rapports/hotspot, finition/documentation consolidée. Suivi détaillé docs/PLAN_AMELIORATIONS.md à créer. Réel séparé : F07 absent, E08 BLOQUÉ, matériel REPORTÉ ; aucune autorisation réseau/OS/service/production implicitement déduite de « tout ».
- EN COURS lot1 : rôles admin/opérateur/lecteur simulés et matrice centrale, gardes mutations aux handlers/état, contrôles interdits désactivés et test de refus sans effet, réévaluation après changement de rôle. Apparence/langue/consultation/exports locaux accessibles ; pas un RBACserveur. Checkout réassocié même branche après comparaison octetparoctet sans différence(index revenuaucommit source, fichiers livrés conservés).
- Plancomplet créé docs/PLAN_AMELIORATIONS.md : toutes améliorations acceptées réparties en7lots et statuts, aucun item effacé/abandonné silencieusement. Programmeglobal EN COURS ; les prochains lots(accessibilité/erreurs/retry puis complémentsmétier) restent ouverts. Réel/F07/E08/matériel explicitement séparés.
- Lot1implémenté : AccessProvider/matricefermée9actions/3rôles, RolePanel sélecteur et testrefussanseffet, PermissionButton disable+garde, protectedState et helpers/formulaires revérifient rôlecourant ; lecture/navigation/exports/rapports/apparence permislecteur, métieropérateur, configadmin. Implémentation transverse fichiers/hotspot/alertes/services/maintenance/sécurité/paramètres, confirmations et olddispatch ; rôleabsentJSON, maintenancecumulative, cancelfermer libres. Paslogin/RBACserveur, chacun peut changer rôlefictif ; aucune dépendance/backendnouveau.
- Validation **141tests frontend/34fichiers verts**56,55s dont6nouveaux tests(matricecomplète/unknown, lecturevsécriturelecteur, opérateurvsadmin, refusFR/EN, downgradeconfirmation+réactivationDOM, olddispatch/helpers). Lint/TS/format/deuxbuilds/check:demo/audit0vulnérabilité verts ; JS314,63kB/97,26gzip CSS21,04kB/4,93gzip. Déploiement/CI à suivre avant FAIT lot1, programmeglobal pas terminé.
- Livraison lot1 **FAIT (simulation uniquement)** : commit1d6b931, CI47565111748 SUCCESS(frontend/backend/audit) ; Vercel dpl_4oUiANxjN7aGBgmEWR61ZKyyTPwa READY/PROMOTED en21,146s, alias https://phonenas-mock-demo.vercel.app assigné. Dernier build JS314,65kB/97,28gzip CSS21,04/4,93. Aucun test visuel/terrain ajouté par ce déploiement. **Programme complet EN COURS** ; lots2–7 non clôturés. Durée de cette séquence de livraison : environ4min, hors développement/tests précédents ; prochaine priorité accessibilité/erreurs/retry. AvertissementCI actionsNode20 forcéesNode24 nonbloquant à traiter séparément.

## 2026-11-30 — Lot2 : accessibilité/erreurs et comparaison synthèse–Monitoring
- EN COURS avant modification. Périmètre : états chargement/échec/retry annulable dans Monitoring, focus et distinction explicite des deux vues ; pas de capteur/backend réel. Lot2global reste partiel tant que les autres parcours ne sont pas audités.
- Lot2 tranche1 implémentée : distinction synthèse/Monitoring explicitéeFR/EN, liensretour, tableaunatif48pointsCPU identiquesCSV ; lectureMonitoring chargement/échec/retry600ms/annulation/cleanup sansfetch et exportmasquéenattente ; focus titreaprèsnavigation sansautofocus/langue, Échapretourdéclencheur ; textesecondairesombre éclairci, summary44px. Fichiers Demo/Overview/Monitoring/LoadScenario/index.css/tests/traductions ; docs/COMPARAISON_VUES.md inventorie sources et limites. Harmonisationmétriquesintermoduleslot6nonrésolue.
- Validation locale : **144tests/35fichiersPASS**,3nouveauxtests ; initialcontratmenu attendaitfocusdéclencheur aprèsnavigation, adaptéautitre(et ajoutpreuveÉchap). Lint/format/TS/builds/checkdemo/audit0verts. JS321,40kB99,14gzipCSS21,19kB4,95gzip. Aucunbackend/dépendance/équipementmodifié. Lot2global **PARTIEL** : autresparcours/contrastes/recettevisuelleàpoursuivre ; CIetdéploiementàconsigner.
- Livraison tranche1 lot2 : **ff0e83b**, CI **47643559599 SUCCESS** (frontend/backend/audit) ; Vercel **dpl_9g7F3idp2L5h5aHV8NmHWCaFkc8T READY/PROMOTED**,22,858s, alias https://phonenas-mock-demo.vercel.app. Fetch public ?demo=lot2 confirme textes sources distinctes, tableauCPU et scénariolecture ; extraction incluant hidden n'est pas preuve visuelle exhaustive. Durée séquence environ10min (dont3exécutionssuite, dernière48,86s). Aucun test physique/production. Tranche livrée ; lot2 et programme global restent PARTIEL/EN COURS. Prochaines priorités : autresparcourschargement/erreur, revueconfirmations/focus, puis alertesavancées.

## 2026-11-30 — Poursuite de tous les lots restants
- EN COURS avant modification : lots2–7 demandés dans leur intégralité. Commencer par moteur alertes simulé (édition/suppression confirmée, cooldown/hystérésis/silence/actions fermées), puis services/maintenance/fichiers/rapports/hotspot et audit. Aucun service réel, réseau, équipement ni secret autorisé implicitement. Ne pas clôturer un item sans tests/preuve.
- Implémentations des lots3–6 et tranches2/7 : moteuralertesT0 validé(cooldown/hystérésis/silence), édition/suppressionconfirmée avec résolutionépisode et historiqueconservé, actionsferméesjournal/backupavecmaintenance/permission ; pannes/health/réparationservicesmax3cyclesparincident ;24logs/rétention1–90j/purgeconfirmée/rapportoptimisation/CPUcap+timerprofilpersonnalisé ; transfertpause/échec/reprise,checkpointcatalogue200max/restaurationconfirmée,lecteurmédiaschématique10smuet ;14métriques+détailsA01–10/étatsindisponibles, valeursdesynthèseréutilisablesdansrèglesetrapport,8instantanésrévisionsmonotones,hotspot6intervalles+lectureerreur/retry ; liensynthèse→rapportsétatuniqueetpanneaucapacités/réserves.
- Lecturepartagée7zones(Monitoring/Services/Fichiers/Alertes/Sécurité/Maintenance/Hotspot) :600ms/retryannulable,aucunfetch,étatdesenfantsconservémasqué ; paramètres/diagnostic conservent leurs échecs dédiés. Nouveauxcontrôlesprotégés,confirmationsOverlayannulables,guardescomplémentairesbornes/maintenance,copievaleurscourantesversscénarioetPDFtestée. AucunevalidationréelleSSE/SMART/réseau/codec/restic/cataloguecontenu.
- Tests **170PASS/38fichiers93,88s**(+26vs144) : moteur4tests,parcourstransverses13tests,accessibilité9tests(36combinaisonsaxe+2modales+4palettes), suitesexistantesconservées ; lint/TS/format/builds/checkdemo/audit0verts. JS364,15kB112,62gzipCSS21,27kB4,97gzip,9statiques. Ajoutdevseulementaxe-corejustifiéauditDOM,aucunruntime/backendnouveau. Échecsintermédiaires : sélecteurstable/headingdevenusambigus→scopélesrequêtes/nomméslessections ; focusrapportécrasépartitre→prioritédemandeexplicite ; testcleanupglobalincluaittimerdefocusjsdom→preuveclearTimeoutsurID600msexact. Tousrésolusavantlivraison.
- Étatconsolidé docs/RECETTE_LOTS_RESTANTS.md : **programme EN COURS**, lots2/7visuel/accessibilitéexhaustiverestentPARTIELS(pasnavigateur/mesurerendu). Les simulateursparcyclesdéclarés/médiasmuets/cataloguemémoire sontexplicitementnommés ; pasderéductionducahier réel. F07backendabsent/E08BLOQUÉ/nonabandonné/VPN-TLSpartiels/matérielREPORTÉ conservés. CIetdéploiementencoursavantclôturedesitemsmocklivrables.
- Finition FR/EN avant bilan : statuts capture/restauration et rapportpurge stockés en clés structurées puis traduits au rendu (pas de chaînefigée). Nouveau test changementlanguesansrejouermutation ;14testsRemainingLotsPASS. Lint/TS/format/buildpreview/checkdemoverts ; JS364,34kB112,68gzip. CIcomplèteàconfirmer surcecorrectif.
