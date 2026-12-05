# Recette de sortie Phase 2 — v0.2.0

Date de session : 2026-11-30. Référence d'état : `SUIVI_PROJET.md`.

## Décision et périmètre

**Développement Phase 2 FAIT et recette PC/mock validée.** Toutes les exigences
Phase 2 du registre B/C/D sont implémentées, y compris les Should et Could qui
restaient ouverts. Aucun de ces éléments n'est abandonné ou remplacé par une
simple promesse de test matériel. Le jalon J3 est démontré **en simulation** par
la confirmation UI et l'action API auditée ; aucun redémarrage réel n'est attesté.

Conformément à l'autorisation utilisateur, **la recette Android/Termux, les effets
réels et les KPI matériels restent REPORTÉS à la fin du développement**. Ce bilan
n'atteste ni compatibilité native, ni stabilité prolongée, ni préparation à une
exposition Internet. La Phase 3 est la prochaine phase de développement, non
implémentée par ce lot. Les phases 4–6 restent distinctes et ouvertes.

## Contrôles rejoués après les corrections de sécurité

Commande : `python3 scripts/validate.py` (sortie finale réussie).

| Contrôle | Résultat |
|---|---|
| Ruff lint + format | OK, 81 fichiers |
| mypy strict | OK, 41 modules applicatifs |
| pytest + couverture | **216 tests**, **87,78 %**, 3576 instructions / 437 manquantes ; seuil 70 % respecté |
| Alembic | upgrade chaîne 0001→0013 sur SQLite temporaire ; `alembic check` sans dérive |
| ESLint / TypeScript / Prettier | OK |
| Vitest/jsdom | **44 tests**, 13 fichiers |
| Build Vite | OK ; JS **103,05 kB gzip**, CSS **2,49 kB gzip**, HTML 0,35 kB gzip (budget page <400 Ko) |
| `npm ci` puis `npm audit` | Installation reproductible depuis lock ; **0 vulnérabilité signalée** |
| `pip check` | Pas de dépendance incompatible |
| `pip-audit --vulnerability-service pypi` | **0 vulnérabilité connue signalée** ; paquet local PhoneNAS non publié sur PyPI exclu du scan, couvert par revue/tests |

Les audits de dépendances sont un instantané de leurs bases d'avis, pas une preuve
d'absence de faille. Les fichiers temporaires des outils ne sont pas livrés dans Git.

## Matrice de preuve fonctionnelle

Les chemins de tests ci-dessous sont relatifs à `backend/tests/`, sauf mention
frontend. Chaque ligne est **FAIT PC/mock**, essais matériels **REPORTÉS**.

| Exigence | Réalisation / preuve principale |
|---|---|
| FR-B02 — actions | `service_actions.py` ; `test_auth.py` (whitelist, RBAC, audit préalable/résultat, budget durable, annulation) ; frontend `ServicesPanel.test.tsx` (restart confirmé, lecteur interdit) |
| FR-B03 — logs | `service_logs.py`, `log_parsers.py` ; `test_service_logs.py`, `test_log_parsers.py`, `test_pixel_mock.py` ; tail SSE borné, filtre, formats sûrs documentés |
| FR-B05 — auto-réparation | `auto_repair.py` ; `test_auto_repair.py` ; opt-ins, durée continue, fraîcheur, propriétaire révoqué, compteur partagé |
| FR-B06 — ports | `service_ports.py` ; `test_service_ports.py` ; frontend `ServicePortsPanel.test.tsx` ; inode/PID direct, permissions/partiel, sans scan |
| FR-B07 — checks | `check_config.py`, `custom_checks.py` ; `test_custom_checks.py` ; HTTP/TCP/commande nommée, huit cibles, concurrence/deadlines, off, pas de DNS/public/proxy/redirect ; métriques utilisables par règles |
| FR-B08 — déclaration sans code | Settings + ServiceProvider + catalogue services existant ; `test_advisory.py` (configuration et nouveau service visible lecture seule), guide `ADMINISTRATION_SERVICES.md` ; configuration serveur puis redémarrage autorisé, pas d'installation de service |
| FR-C01 — cleanup | `cleanup.py` ; `test_cleanup.py` ; aperçu, confirmation liée utilisateur/jeton, récursion bornée, racines typées, liens/changements refusés, audit avant effet |
| FR-C02 — rotation | `managed_logs.py` ; `test_managed_logs.py` ; journaux applicatifs dédiés privés, rotation/rétention configurables ; pas de suppression des logs tiers |
| FR-C03 — profils | `power.py` ; `test_power.py` ; workers 1–8, intervalle, seuil, états souhaités ; application services séparée/versionnée/confirmée |
| FR-C04 — scheduler | `scheduler.py` ; `test_scheduler.py` ; cron-like, catalogue nommé, historique, owner actif, opt-in, pas de double occurrence |
| FR-C05 — SQLite | `database_maintenance.py`, `metric_store.py` ; `test_scheduler.py`, `test_metric_store.py` ; OPTIMIZE/purge/rétentions, garde thermique et audit |
| FR-C06 — processus | `process_advice.py` ; `test_advisory.py` ; top CPU/RSS même UID, bornes, PID réutilisé/inaccessible, conseil sans kill ; frontend `DiagnosticsPanel.test.tsx` |
| FR-C07 — thermique | `power.py`, gardes cleanup/scheduler/backup ; `test_power.py`, `test_maintenance_mode.py`, `test_pixel_mock.py` ; nouvelles tâches lourdes suspendues |
| FR-C08 — maintenance | `maintenance_mode.py`, `sqlite_backup.py` ; `test_maintenance_mode.py` ; mode durable, bannière, blocage lourd/auto, copie SQLite avant restart manuel |
| FR-C09 — prévision | `advisory.py` ; `test_advisory.py` ; régression horaire, R², fraîcheur, trous, horizon et données insuffisantes ; intégration SQLite + UI |
| FR-C10 — conseils | `advisory.py` ; `test_advisory.py` ; température/disque récents, batterie pleine 72 heures complètes observées avec couverture, refus sur données absentes/périmées ; aucune action implicite |
| FR-D01/D03 — règles/épisodes | `alert_rules.py` ; `test_alert_rules.py` ; seuil/durée/opérateur/sévérité/ack/résolution/version/propriétaire ; frontend `AlertsPanel.test.tsx` |
| FR-D02 — canaux | `notification_channels.py`, `notifications.py` ; `test_notification_channels.py`, `test_alert_rules.py` ; Telegram/ntfy/SMTP TLS/SMS simulés, destinations serveur seulement |
| FR-D04/D06 — anti-spam/silence | `alert_rules.py` ; `test_alert_rules.py` ; hystérésis, déduplication, cooldown, regroupement par tick, silence UTC sauf critique |
| FR-D05 — actions conditionnelles | `automations.py` ; `test_automations.py` ; une intention/épisode, réévaluation, restart/profil, cleanup toujours confirmé ; frontend `AutomationsPanel.test.tsx` |
| FR-D07 — historique | API alertes/audit + interface filtrée ; `test_alert_rules.py`, frontend `AlertsPanel.test.tsx` |
| FR-D08 — test notification | `notification_tests.py` ; `test_notification_tests.py` ; frontend `NotificationTestPanel.test.tsx` ; confirmation admin, limite durable, outbox sans fausse preuve de livraison |
| Rôles/audit Phase 2 | `test_auth.py`, `test_power.py`, `test_cleanup.py`, `test_scheduler.py`, `test_maintenance_mode.py` ; administration comptes et audit UI ; ne valide pas tout le Module F/Phase 4 |

## Dépendances corrigées avant clôture

Les scans initiaux ont signalé des vulnérabilités, ce qui a retardé la clôture.
Mise à niveau des mêmes outils/bibliothèques, sans nouveau service ou moteur :
Vite 6.4.6 (pas de migration Vite 8/Rolldown), Vitest 4.1.12, React Router 7.18.7,
i18next 26.7.2 (borne corrigée >=26.3.4), zod 4.6.7 ; pytest >=9.0.3, pytest-asyncio >=1.3.
Pip/setuptools du venv de recette ont aussi été actualisés. React 18 est conservé.
Node **22.12+** pour le développement/build (CI déjà Node 22) ; le frontend compilé
ne requiert pas Node sur le téléphone. Les bornes de version/lock sont livrées.
Un défaut npm 10 lors de la résolution initiale a nécessité npm 11 pour régénérer
le lock ; `npm ci` avec npm 10 a ensuite été validé sans contournement des peers.

## Écarts au cahier, limites et reports explicites

- API organisées en routes actuelles (`/alerts/rules`, `/health-checks`, etc.),
  plutôt qu'en copies exactes des routes indicatives du cahier. UI intégrée au
  dashboard, pas une application séparée par module ; fonctions réellement accessibles.
- Mono-worker/instance ; pas d'exactly-once entre SQLite et un effet externe, pas
  d'annulation d'un effet déjà engagé. Intentions inconnues après crash à inspecter,
  pas à rejouer aveuglément. Historique borné en lecture, rétention physique de
  certains historiques/audits non automatisée : surveiller la taille de la DB.
- Cleanup : racines dédiées seulement, aperçu/confirmation obligatoires même dans
  une règle automatique. Garanties limitées face à un attaquant du même UID ou aux
  bind mounts ; pas de sandbox noyau. Aucune suppression dans le dépôt/production.
- Logs tiers : formats fermés et normalisés pour ne pas divulguer identités/URI/
  secrets, inconnus ignorés ; rotation automatique limitée aux logs propres dédiés.
- Profils : réglages internes puis application confirmée des services un par un,
  pas d'arrêt implicite de service lors d'un simple changement de profil.
- Commandes santé : catalogue `service.status`, pas de shell arbitraire ; HTTP sans
  authentification/TLS et IP LAN/loopback seulement. Configurations côté serveur,
  redémarrage autorisé requis ; rien n'est activé dans une instance réelle par ce lot.
- Prévisions et recommandations échantillonnées, non garanties ; pas de réglage
  matériel de charge batterie ou écriture sysfs. Détails/bornes dans `MAINTENANCE_PHASE2.md`.
- Copie maintenance SQLite **non chiffrée**, pas une sauvegarde NAS et ne valide pas
  FR-F09 (Phase 4). Restaurer une ancienne DB peut restaurer des sessions : procédure
  de rotation/révocation en production à valider en Phase 4. Pas de reboot automatique.
- **REPORTÉ** : builds natifs Pydantic/Argon2id Termux, permissions SELinux/sysfs/
  proc, Termux:API/runit réels, réception des quatre canaux, LAN réel, ressources
  <150 Mo/<5 % CPU, stabilité longue, J3 sur appareil. Aucune substitution scrypt/
  Pydantic v1, ni preuve matérielle inventée, ni abandon de Must.

## Exploitation et retour arrière

Defaults : toutes mutations, copies, notifications, automations et sondes restent
off sans configuration/opt-in. Ni hotspot/MikroTik/NAT/DNS/firewall ni téléphone de
production touchés. Avant déploiement : revue des opt-ins, sauvegarde cohérente
privée de SQLite, migration Alembic application arrêtée et un seul worker. Ne pas
utiliser cette recette simulée comme autorisation de tester sur production.

Retour arrière : flags off, application arrêtée, version précédente + restauration
de la copie pré-upgrade selon le schéma concerné. Les migrations récentes refusent
un downgrade destructif automatique. Ne jamais publier la DB, le `.env`, les copies
ou les rapports contenant des destinations privées.
