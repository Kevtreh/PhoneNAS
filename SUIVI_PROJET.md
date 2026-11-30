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
| Version courante | 0.0.1 (squelette Phase 0) |
| Phase courante | Phase 0 — Cadrage et faisabilité (EN COURS, ~50 %) |
| Dernière mise à jour | 2026-11-30 |
| Avancement global | ~7 % (Phase 0 à 50 %, autres à 0 %) |
| Prochaine action | Appliquer l’alternative ADR-10 (Pydantic v1 / FastAPI < 0.100, suppression `pydantic-settings`) et valider `argon2-cffi` sur le Pixel, puis rejouer `check-termux.sh` et cocher J1 |
| Bloquants | J1 PARTIEL : `pydantic-core` n’a aucun wheel Android et ne compile pas (Rust) ; `argon2-cffi` non validé (build CMake interrompu) ; capteurs sysfs/Proc illisibles (R2) |

| Phase | Avancement | Jalon | Statut |
|---|---|---|---|
| 0 — Cadrage et faisabilité | 75 % (PARTIEL) | J1 | EN COURS — exécution Pixel faite le 2026-11-30 |
| 1 — MVP Monitoring | 0 % | J2 | À FAIRE |
| 2 — Administration et optimisation | 0 % | J3 | À FAIRE |
| 3 — NAS | 0 % | J4 | À FAIRE |
| 4 — Sécurité et accès distant | 0 % | J5 | À FAIRE |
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
| FR-B02 | Démarrer / arrêter / redémarrer un service (liste blanche) | M | 2 | À FAIRE | | |
| FR-B03 | Logs d'un service en direct (tail) avec filtre | M | 2 | À FAIRE | | |
| FR-B04 | Détecter un service tombé et le signaler | M | 1 | À FAIRE | | |
| FR-B05 | Auto-réparation : redémarrage auto avec compteur anti-boucle (max 3 essais/10 min) | S | 2 | À FAIRE | | |
| FR-B06 | Vérifier les ports en écoute et les rattacher à leur service | S | 2 | À FAIRE | | |
| FR-B07 | Vérifications de santé personnalisées (HTTP, TCP, commande) | S | 2 | À FAIRE | | |
| FR-B08 | Déclarer de nouveaux services sans modifier le code | C | 2 | À FAIRE | | |

### 2.3 Module C — Optimisation et maintenance

| ID | Exigence (résumé) | Prio | Phase | Statut | Preuve | Date |
|---|---|---|---|---|---|---|
| FR-C01 | Nettoyage caches/temporaires/logs avec aperçu avant suppression (dry-run) | M | 2 | À FAIRE | | |
| FR-C02 | Rotation et purge automatiques des logs (rétention configurable) | M | 2 | À FAIRE | | |
| FR-C03 | Profils d'énergie Performance / Équilibré / Éco personnalisables | M | 2 | À FAIRE | | |
| FR-C04 | Planificateur de tâches de maintenance (cron-like) avec historique | M | 2 | À FAIRE | | |
| FR-C05 | Maintenance de la base (VACUUM/ANALYZE) et purge des anciennes métriques | M | 2 | À FAIRE | | |
| FR-C06 | Détection des processus gourmands avec suggestion d'action | S | 2 | À FAIRE | | |
| FR-C07 | Throttling thermique : pause des tâches lourdes au-dessus d'un seuil | S | 2 | À FAIRE | | |
| FR-C08 | Mode maintenance : bannière, blocage des opérations lourdes, sauvegarde avant redémarrage | S | 2 | À FAIRE | | |
| FR-C09 | Prévision « disque plein dans X jours » par régression | C | 2 | À FAIRE | | |
| FR-C10 | Recommandations automatiques (ex. batterie à 100 % depuis 72 h) | C | 2 | À FAIRE | | |

### 2.4 Module D — Alertes et automatisation

| ID | Exigence (résumé) | Prio | Phase | Statut | Preuve | Date |
|---|---|---|---|---|---|---|
| FR-D01 | Règles d'alerte sur seuils (métrique, opérateur, valeur, durée) | M | 1 | À FAIRE | | |
| FR-D02 | Notification Telegram, e-mail, ntfy et SMS (`termux-sms-send`) | M | 1→2 | À FAIRE | Phase 1 : Telegram ; e-mail/ntfy/SMS en Phase 2 | |
| FR-D03 | Sévérité (info/avertissement/critique), accusé de réception, résolution | M | 2 | À FAIRE | | |
| FR-D04 | Anti-spam : regroupement, délai entre répétitions, hystérésis | M | 1 | À FAIRE | | |
| FR-D05 | Règles « si… alors… » : condition → action (restart, nettoyage, profil, notification) | S | 2 | À FAIRE | | |
| FR-D06 | Plages horaires de silence (sauf alerte critique) | S | 2 | À FAIRE | | |
| FR-D07 | Page d'historique des alertes avec filtres | M | 1 | À FAIRE | | |
| FR-D08 | Test d'envoi de notification depuis l'interface | S | 2 | À FAIRE | | |

> Seuils par défaut proposés (§7.4 du cahier) : CPU ≥ 42 °C / ≥ 48 °C · batterie ≥ 38 °C / ≥ 43 °C · batterie ≤ 30 % / ≤ 15 % (sans charge) · disque ≥ 85 % / ≥ 95 % · RAM dispo ≤ 15 % / ≤ 7 % · service tombé : immédiat · uplink perdu ≥ 1 min / ≥ 5 min.

### 2.5 Module E — Fonctions NAS (Phase 3)

| ID | Exigence (résumé) | Prio | Phase | Statut | Preuve | Date |
|---|---|---|---|---|---|---|
| FR-E01 | Explorateur web : navigation, création de dossier, renommage, déplacement, suppression | M | 3 | À FAIRE | | |
| FR-E02 | Upload (multi-fichiers, reprise) et téléchargement avec support `Range` | M | 3 | À FAIRE | | |
| FR-E03 | Aperçus (images, PDF, texte, audio/vidéo en lecture directe) | S | 3 | À FAIRE | | |
| FR-E04 | Corbeille avec restauration et purge automatique | M | 3 | À FAIRE | | |
| FR-E05 | Cloisonnement : racines autorisées, aucune traversée, quotas par utilisateur | M | 3 | À FAIRE | | |
| FR-E06 | Liens de partage temporaires (expiration, mot de passe optionnel, limite de téléchargements) | S | 3 | À FAIRE | | |
| FR-E07 | Serveur WebDAV intégré | S | 3 | À FAIRE | | |
| FR-E08 | Partage SFTP ou SMB selon faisabilité | C | 3 | À FAIRE | | |
| FR-E09 | Sauvegardes planifiées (rsync ou restic), source locale ou distante vers le Pixel | S | 3 | À FAIRE | | |
| FR-E10 | Rapport d'exécution des sauvegardes et vérification d'intégrité | S | 3 | À FAIRE | | |
| FR-E11 | Détection de doublons par empreinte (hash) | C | 3 | À FAIRE | | |
| FR-E12 | Gestion disque USB-OTG : détection, point de montage, espace | C | 3 | À FAIRE | | |

### 2.6 Module F — Sécurité et administration

| ID | Exigence (résumé) | Prio | Phase | Statut | Preuve | Date |
|---|---|---|---|---|---|---|
| FR-F01 | Authentification identifiant + mot de passe (Argon2id) | M | 1 | À FAIRE | | |
| FR-F02 | Authentification à deux facteurs (TOTP) | S | 4 | À FAIRE | | |
| FR-F03 | Rôles et permissions (admin, opérateur, lecteur), RBAC serveur | M | 1 | À FAIRE | | |
| FR-F04 | Jetons d'accès courts + refresh révocable | M | 1 | À FAIRE | | |
| FR-F05 | Journal d'audit : qui, quoi, quand, IP, résultat | M | 1→2 | À FAIRE | Minimal en Phase 1, complet (exploitable, filtrable) en Phase 2 | |
| FR-F06 | Limitation de débit + blocage temporaire après échecs de connexion | M | 1 | À FAIRE | | |
| FR-F07 | Panneau « Exposition » : ports ouverts, services accessibles, tentatives échouées | S | 4 | À FAIRE | | |
| FR-F08 | Gestion des sessions actives et révocation | S | 4 | À FAIRE | | |
| FR-F09 | Sauvegarde chiffrée de la configuration et de la base + test de restauration | S | 4 | À FAIRE | | |
| FR-F10 | Guide d'accès distant via WireGuard ou Tailscale (aucun port exposé) | S | 4 | À FAIRE | | |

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
- [x] `docs/FAISABILITE_TERMUX.md` rédigé + `deploy/termux/check-termux.sh` : vérifie python≥3.11, `/sys/class/thermal`, `/sys/class/power_supply`, `/proc/*`, `termux-battery-status`, `sv`, install réelle des 13 deps dans un venv jetable — **exécuté sur le Pixel le 2026-11-30** (SSH 8022, `u0_a190`), résultats en §4 du doc de faisabilité
- [ ] Capteurs réels lus sur le téléphone (thermique, batterie) ou alternative documentée — PARTIEL : sysfs thermal/batterie illisibles, `dumpsys` absent, Termux:API non installée ; repli « indisponible » à prévoir (R2)
- [x] Décision SQLite vs MariaDB consignée en ADR (ADR-02) sur preuve — **Validée** : aiosqlite 0.22.1 + SQLAlchemy 2.1.9 + alembic 1.20.1 installés/importés sur le Pixel, module `sqlite3` 3.54.1
- [ ] **J1** : toutes les dépendances retenues sont installables sur le Pixel, ou une alternative est choisie et documentée — **PARTIEL** : alternative pydantic v1 prouvée installable (§4.2) mais non implémentée ; `argon2-cffi` non validé

### Phase 1 — MVP Monitoring (J2)
- [ ] Interface `MetricProvider` + providers `android/`, `linux/` et provider simulé pour les tests ; chaque lecteur isolé (timeout, `None` si indisponible)
- [ ] Collecteur : tampon circulaire en mémoire, écriture par lots, agrégats 1 min / 1 h / 1 jour, rétention automatique (§9.5)
- [ ] Auth : login, refresh, logout, `/auth/me`, rôles admin/opérateur/lecteur, limitation de débit
- [ ] API : `/health`, `/system/overview`, `/system/stream` (SSE), `/system/metrics`, `/services` (+ `/system/processes`, `/system/battery`, `/system/storage`, `/system/network`, `/system/health-score` si S inclus)
- [ ] Frontend : connexion, tableau de bord temps réel (cartes + mini-graphiques + score de santé), page Monitoring (1 h/24 h/7 j/30 j), thème sombre, responsive
- [ ] Alerte : une règle de seuil + notification Telegram, avec anti-spam
- [ ] Déploiement sur le Pixel : services runit `phonenas-api`, `phonenas-collector`, `phonenas-scheduler` ; nginx (front statique + proxy `/api`)
- [ ] Consommation mesurée et comparée aux KPI (§3.2), consignée en section 12
- [ ] **J2** : dashboard temps réel et alerte Telegram fonctionnels sur le Pixel

### Phase 2 — Administration et optimisation (J3)
- [ ] Actions de services start/stop/restart via liste blanche (rôle opérateur), auditées
- [ ] Logs de services en direct (tail + SSE, filtre) ; ports en écoute rattachés aux services (FR-B06)
- [ ] Auto-réparation avec compteur anti-boucle (FR-B05)
- [ ] Nettoyage avec dry-run puis exécution (FR-C01) ; rotation/purge des logs (FR-C02) ; maintenance de la base (FR-C05)
- [ ] Profils d'énergie Performance/Équilibré/Éco + throttling thermique (FR-C03, FR-C07)
- [ ] Moteur de règles complet + règles « si… alors… » + canaux e-mail/ntfy/SMS + plages horaires de silence (FR-D02→D06)
- [ ] Planificateur de tâches avec historique d'exécution + journal d'audit complet + mode maintenance (FR-C04, FR-C08, FR-F05)
- [ ] **J3** : un service peut être redémarré depuis l'interface, avec audit — démontré avec preuve

### Phase 3 — NAS (J4)
- [ ] Explorateur de fichiers sécurisé (racines autorisées, normalisation, refus `..`, refus liens symboliques sortants, quotas)
- [ ] Upload reprenable + téléchargement avec `Range` + aperçus (FR-E02, FR-E03)
- [ ] Corbeille avec restauration et purge automatique (FR-E04)
- [ ] Liens de partage temporaires + WebDAV (FR-E06, FR-E07)
- [ ] Sauvegardes planifiées (rsync/restic) avec rapport et vérification d'intégrité (FR-E09, FR-E10)
- [ ] Tests de sécurité dédiés traversée de chemin / symlinks / quotas (RC-04) — tous verts
- [ ] **J4** : fichier envoyé, partagé, sauvegardé et restauré — démontré avec preuve

### Phase 4 — Sécurité et accès distant (J5)
- [ ] 2FA TOTP (FR-F02) + gestion/révocation des sessions (FR-F08)
- [ ] Panneau « Exposition » : ports ouverts réels vs liste attendue, alerte sur écart (FR-F07)
- [ ] Sauvegarde chiffrée de la configuration et de la base + test de restauration (FR-F09)
- [ ] En-têtes de sécurité (HSTS, CSP, X-Content-Type-Options, Referrer-Policy), CORS strict
- [ ] Audit des dépendances (`pip-audit`, `npm audit`) sans vulnérabilité critique/élevée ouverte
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
| 2026-11-30 | 0 | Exécution de `check-termux.sh` sur le Pixel via SSH (8022) + tests ciblés : ADR-02 validée, blocage `pydantic-core` confirmé, alternative pydantic v1 prouvée, capteurs sysfs illisibles | J1 : lever le blocant « accès téléphone » | `docs/FAISABILITE_TERMUX.md` §3-§7, `SUIVI_PROJET.md` | commit à venir |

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
| 2026-11-30 | correctif (documenté) | Alternative ADR-10 proposée : `fastapi<0.100` + `pydantic<2`, suppression de `pydantic-settings` au profit d'un `dataclass` + `os.environ` | `pydantic-core` sans wheel Android et compilation Rust impossible sur le Pixel | Évite le blocage R1 ; nécessite adaptation des modèles en Phase 1 | `backend/pyproject.toml`, `backend/app/core/config.py` (à modifier) | agent — **à valider par le demandeur** |

---

## 8. Décisions (ADR)

| ID | Date | Décision | Alternatives écartées | Raison | Statut |
|---|---|---|---|---|---|
| ADR-01 | 2026-11-30 | FastAPI plutôt que Django ou Flask | Django, Flask | Asynchrone, typé, OpenAPI natif, léger (cahier §9.6) | Validée |
| ADR-02 | 2026-11-30 | SQLite (WAL) par défaut, MariaDB/PostgreSQL optionnels | MariaDB, PostgreSQL | Zéro service supplémentaire, moins de RAM ; SQLAlchemy permet de changer (cahier §9.6). **Preuve PC** : aiosqlite 0.22.1 + SQLAlchemy 2.1.9 + alembic 1.20.1 OK. **Preuve Pixel 2026-11-30** : les trois paquets installés/importés sur le téléphone, module `sqlite3` 3.54.1 (CLI absent mais inutile en async) | **Validée** |
| ADR-03 | 2026-11-30 | SSE avant WebSocket | WebSocket | Plus simple, suffisant pour du flux descendant, reprise auto navigateur (cahier §9.6) | Validée |
| ADR-04 | 2026-11-30 | Front compilé hors du téléphone | Node sur Termux | Évite d'installer Node et d'encombrer le téléphone (cahier §9.6) | Validée |
| ADR-05 | 2026-11-30 | Actions en liste blanche uniquement | Shell libre | Réduit drastiquement le risque d'exécution arbitraire (cahier §9.6, §14.3) | Validée |
| ADR-06 | 2026-11-30 | Pas de dépendance au root | Root Android | Large compatibilité, risque réduit (cahier §9.6) | Validée |
| ADR-07 | 2026-11-30 | Couche provider abstraite (android/linux/simulé) | Lecture directe dans le code métier | Développement et tests sur PC, déploiement sur téléphone (cahier §9.6) | Validée |
| ADR-08 | 2026-11-30 | `uvicorn` sans extra `[standard]` (pas de uvloop) | `uvicorn[standard]` | SSE n'a pas besoin de uvloop ; évite une lib Cython/Rust compilée sur Termux (R1) | Validée (à confirmer sur Pixel) |
| ADR-09 | 2026-11-30 | Pas de `slowapi` : middleware maison de limitation de débit (Phase 1) | slowapi | Une dépendance de moins ; cahier §10.1 autorise explicitement le middleware maison | Validée |
| ADR-10 | 2026-11-30 | Repli sur `pydantic<2` + `fastapi<0.100`, suppression de `pydantic-settings` (config par `dataclass`/`os.environ`) | Pydantic v2 (compilation Rust sur Termux), MariaDB | Preuve Pixel : pydantic 1.10.27 + fastapi 0.99.1 installés et importés ; aucun wheel Android pour `pydantic-core` (2.0.0→2.50.5). Évite R1 ; modèles Phase 1 à écrire en syntaxe v1 | **Proposée — en attente de validation utilisateur** |

---

## 9. Écarts au cahier des charges

| Date | Exigence | Écart (modifiée / reportée / abandonnée) | Justification | Validation requise | Statut |
|---|---|---|---|---|---|
| — | — | Aucun écart à ce jour | — | — | — |

> Règle : toute déviation du cahier est inscrite ici avec motif et validation du demandeur. Le cahier reste figé ; les changements passent par cette section, pas par une réécriture silencieuse.

---

## 10. Risques et problèmes

| ID | Risque / problème | Prob. | Impact | Mitigation prévue | Statut |
|---|---|---|---|---|---|
| R1 | Dépendance Python impossible ou très lente à installer sur Termux | Moy. | Élevé | Phase 0 : `check-termux.sh` installe les 13 deps dans un venv jetable sur le Pixel. Risques résiduels identifiés : `pydantic-core` (Rust) et `argon2-cffi-bindings` (C) — wheels `android` à confirmer ; alternatives : paquets `pkg` Termux, compilation Rust/clang, épinglage de version avec wheel | Ouvert — **en cours de levée** |
| R2 | Capteurs inaccessibles selon la version d'Android | Moy. | Moyen | Providers multiples avec repli, affichage « indisponible » propre | Ouvert |
| R3 | Android tue les services en arrière-plan | Élevée | Élevé | `termux-wake-lock`, exclusion optimisation batterie, Termux:Boot, chien de garde | Ouvert |
| R4 | Surchauffe ou gonflement de la batterie (charge permanente) | Moy. | Élevé | Alertes température, throttling, reco limite de charge 80 %, surveillance santé batterie | Ouvert |
| R5 | Usure du stockage flash par écritures fréquentes | Moy. | Moyen | Écriture par lots, agrégats, rétention automatique, logs limités | Ouvert |
| R6 | L'outil de supervision consomme trop (RAM/CPU) | Moy. | Moyen | Budgets de ressources, profil Éco, mesure continue vs KPI | Ouvert |
| R7 | Faille de sécurité (commande arbitraire, traversée de chemin) | Faible | Critique | Liste blanche, tests dédiés, revue, `pip-audit`/`npm audit` | Ouvert |
| R8 | Exposition accidentelle sur Internet | Faible | Critique | Panneau « Exposition », VPN obligatoire, aucune redirection de port sur la box | Ouvert |
| R9 | Perte de données NAS (téléphone défaillant) | Moy. | Élevé | Sauvegardes hors téléphone, avertissement clair : pas un stockage unique | Ouvert |
| R10 | Dépassement de planning | Moy. | Moyen | Priorisation MoSCoW, MVP court, livraisons incrémentales par phase | Ouvert |
| R11 | Perte de session ou du routeur lors des tests réseau | Faible | Moyen | Rollback prêt avant toute modif, compte routeur dédié à droits minimaux | Ouvert |

---

## 11. Dette technique et idées d'amélioration

| ID | Description | Priorité | Phase cible |
|---|---|---|---|
| DT-01 | Documenter l'installation complète d'un zéro-état (téléphone vierge → panneau opérationnel) | Haute | 6 |
| DT-02 | Intégration continue : exécution automatique des tests sur push (GitHub Actions), obligatoire dès le 1er commit de code | Haute | 0 |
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
| 2026-11-30 | n/m (non déployé) | n/m | n/m | n/m | 60 % (squelette) | Backend Linux 3.11.2 : 3 tests verts, ruff/mypy strict OK. Front : build 77,78 Ko gzip. KPI cibles en section 3. |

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

### Session 2026-11-30 — Exécution J1 sur le Pixel (accès SSH Termux)
- **Date / durée / phase** : 2026-11-30 · ~40 min · Phase 0 (jalon J1)
- **Réalisé** : connexion SSH au Pixel (`kevtreh@192.168.1.24:8022`, clé `id_ed25519_taimen_client`, uid `u0_a190`) ; transfert de `deploy/termux/check-termux.sh` via `scp -O` ; exécution du script ; complément par deux venv ciblés pour isoler les blocages.
- **Preuves principales** : Python 3.14.10, pip 26.3, `sv`, nginx et `termux-wake-lock` présents ; SQLAlchemy 2.1.9, aiosqlite 0.22.1, alembic 1.20.1, APScheduler 3.11.3, httpx 0.29.0, uvicorn 0.55.0, PyJWT/pyotp/aiofiles installés et importés ; module Python `sqlite3` 3.54.1. **Échec** : `pydantic-core` (maturin → cible Rust Android non supportée, aucun wheel PyPI Android) ; **`argon2-cffi` non validé** (build CMake interrompu, load ≈ 11). Capteurs thermal/batterie et plusieurs `/proc/*` illisibles (R2 confirmé).
- **Modifications et améliorations** : rapport détaillé dans `docs/FAISABILITE_TERMUX.md` §3-§7 ; ADR-02 passée « Validée » sur preuve Pixel ; ADR-10 proposée (repli pydantic v1, prouvé installable : pydantic 1.10.27 + fastapi 0.99.1).
- **Tests** : aucun test applicatif modifié ; tests d'installation/import réels sur le téléphone. Aucune modification du hotspot ni du MikroTik.
- **Métriques** : load 10–11 pendant la compilation interrompue ; disque 107 Gio libres ; ~2,1 Gio RAM disponible.
- **Problèmes / risques** : J1 reste **PARTIEL** ; R1 confirmé (pydantic v2 ininstallable en l'état), R2 confirmé (capteurs), `argon2-cffi` à requalifier. Aucun paquet système installé sur le device.
- **Décisions à valider** : ADR-10 (repli Pydantic v1) — nécessite l'accord utilisateur avant modification de `pyproject.toml` et de `config.py`.
- **Prochaines actions** :
  1. Valider ou infirmer ADR-10, puis appliquer les changements de dépendances/config.
  2. Retenter `argon2-cffi` avec le paquet système `argon2` (ou lunette de temps dédiée) avant de cocher J1.
  3. Rejouer `check-termux.sh` (idéalement `--keep-venv`) et ne cocher J1 que sur bilan complet.

---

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
