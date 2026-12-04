# Recette Phase 3 — état logiciel PC/mock, réserves explicites

Date de référence : 2026-11-30. Branche arena/d03b1620-phonenas, main inchangée.
Référence unique des statuts : SUIVI_PROJET.md. Historique conservé ; la présente
matrice précise les preuves et limites, elle ne vaut pas test sur Pixel.

## Résultat de la validation globale

`python3 scripts/validate.py` : **316 passed, 1 skipped** backend en61,02s,
couverture87% (5143 instructions,680 non couvertes), seuil70% ; Ruff104 fichiers,
mypy51 modules ; **59 tests frontend/17 fichiers**, ESLint/TS/Prettier OK ; migrations
Alembic0001→0018 et zéro dérive ; builds application et preview isolée OK.
JS application346,47kB/108,63gzip ; preview155,59kB/50,32gzip.

Skip local identifié : test_real_rsync_backup_verify_restore, car rsync absent.
Ce n'est pas un succès. Preuve fournisseur PC précédente : CI47305500997, étape
exigeant vrai rsync puis pytest toutes deux success ; les nouvelles modifications
requièrent leur propre CI (à consigner dans SUIVI après observation).

## Matrice des exigences

| Critère | Preuve logicielle | Limites non masquées |
|---|---|---|
| E01 navigation/mkdir/rename/move/delete | test_nas.py, NasPanel | suppression = corbeille ; pas d'écrasement |
| E02 multifichier/reprise/Range | test_nas_uploads.py, NasPanel.test.tsx ; nouveau processus SQLite indépendant | 64Mio UI ; quota/limite API ; un upload actif/compte ; pas multipart Range |
| E03 image/PDF/texte/audio/vidéo | test_nas.py, test_nas_media.py, NasPanel.test.tsx | images/PDF bornés8Mio, texte256Kio ; Ogg/WAV/MP4 Range cookie60s ; pas de transcodage ; décodage codec réel non attesté par signatures |
| E04 corbeille/restore/autopurge | test_nas.py, test_nas_trash_recovery.py ; migration0018 | legacy sans empreinte non adopté/purgé ; états inconnus inspectés sans replay ; pas de purge réarmée après interruption |
| E05 confinement/quota | tests NAS/uploads/trash/backups | quota cumulé toutes racines, corbeille/temp inclus ; same UID/bind mounts hors frontière ; mono-worker |
| E06 partage temporaire | test_nas_shares.py et NasSharesPanel.test.tsx | compteur de demandes acceptées avant octets, pas de garantie de réception complète ; pas de Range invité |
| E07 WebDAV intégré | test_nas_webdav.py + **vrai webdav4/fsspec** test_dav_client.py | montage virtuel applicatif PC lecture seule ; pas de FUSE/kernel/Windows Basic/écriture ; bearer court, Depth0/1 |
| E08 SFTP/SMB selon faisabilité (Could) | étude docs/NAS_PROTOCOLS_BACKUPS.md + diagnostic /nas/protocols | **service non implémenté, BLOQUÉ** sur isolation et autorisation nouveau service/réseau ; pas remplacé par docs ; pas abandonné |
| E09 sauvegardes planifiées locales OU distantes | test_nas_backups.py, NasBackupsPanel.test.tsx ; cron/réservation durable | alternative locale réalisée ; source distante non implémentée ; rsync optionnel externe ; aucun nouveau daemon ; plafond64Mio/profil |
| E10 rapports/intégrité/restauration | tests backups, corruption et J4 | copies privées locales non chiffrées, manifestes non signés, rétention physique historique non automatisée ; partiels conservés |
| E11 doublons hash | test_nas.py, nas_fs.duplicates | lecture seule,64Mio/1000 entrées bornés ; aucune suppression automatique |
| E12 USB détection/mountpoint/espace | tests sonde sysfs positif/inconnu + storage alias/statvfs | sonde timeout200ms ; permissions Android/USB réels non attestés ; pas de montage/démontage/formatage automatique |

## J4 et séparation des preuves

`test_j4_upload_share_backup_restore_download` réalise la chaîne API : upload
durable → partage invité → sauvegarde → corbeille → restauration nouveau dossier
→ download identique. Fournisseur copie simulé dans un vrai processus pour test
reproductible ; test séparé rsync réel sur runner PC. Le montage webdav4/fsspec
exerce réellement le client tiers/parsing/lecture/seek via transport adapté vers
l'ASGI réel, sans socket ni réponse serveur mockée. Cela prouve le contrat applicatif,
pas un montage noyau de l'OS. Aucun service réseau de test permanent démarré.

## Revue sécurité locale de sortie

- Off par défaut NAS, partage, WebDAV et sauvegardes ; aucun cloud dans le chemin des
  données, SQLite/Auth locaux inchangés ; aucune clé/jeton en code/URL/logs livré.
- Parcours nofollow/dir_fd, nlink1, quotas cross-root, fail-closed si doute ; intention
  DB avant effets et états interrompus non rejoués. Migration0018 additive, pas de
  restauration/purge aveugle d'anciennes entrées sans empreinte.
- Média : grant HttpOnly/SameSite strict/Secure production, audience distincte,
  session révocable, empreinte objet et TTL limité au bearer et60s ; CORP same-origin ;
  URL publique non autorisante ; pas d'accès API avec ce cookie/grant.
- XML PROPFIND UTF-8 ≤4Kio sans DTD/entités,32 propriétés, Depth0/1,1000 entrées ;
  absence Depth bornée0 pour client tiers (déviation RFC explicite), infinity403.
- rsync sans shell/option libre/réseau/delete, timeout60s/enfant attendu, quotas
  restauration toutes racines et destination exclusive ; stdout/stderr non exposés.
- Limites d'audit : revue locale et tests de non-régression, pas pentest indépendant,
  pas assurance contre attaquant même UID, stockage physique compromis ou codec
  navigateur vulnérable. Audit dépendances CI informatif, pas preuve zéro vulnérabilité.

## Écarts au cahier et conditions de clôture

Le périmètre M/S possède une implémentation et des tests PC/mock ; les limites
fonctionnelles sont ci-dessus, pas reclassées en matériel. E08 Could reste BLOQUÉ,
sans abandon ni implémentation prétendue : besoin de décision explicite pour clôturer
la phase logicielle avec cette réserve ou conserver la phase ouverte jusqu'à une
solution isolée approuvée. Pas d'installation/activation SSH/Samba par déduction.

**REPORTÉ matériel uniquement** : compatibilité native Pydanticv2/Argon2id/rsync
Android, permissions Android/SAF/stockage USB, USB-OTG réel, stabilité alimentation,
RAM<150Mo/CPU repos<5% et latence/écriture flash sur Pixel, décodage codecs sur
navigateur cible, J4 physique. Inventaires/fsync synchrones bornés restent un risque
latence documenté ; aucun benchmark positif inventé. Les phases4–6 ne sont pas
ouvertes par une clôture implicite ; pas de tag/release v0.3 à ce stade.

Figma optionnel : lecture dossiers refusée Invalid scope ; aucune maquette lue,
aucun paiement, pas de webhook ni données NAS envoyées. Reconnexion lecture requise
pour exploiter un fichier de design ultérieurement ; aucun effet sur la recette NAS.

## Décision utilisateur de clôture avec réserve

L'utilisateur a explicitement choisi **« Clôturer avec réserve E08 »**. En
conséquence, la phase3 est **FAIT logiciel PC/mock avec réserve E08**. Les passages
historiques ci-dessus demandant une décision décrivent l'état avant ce choix.
FR-E08 reste **BLOQUÉ, non implémenté, non abandonné**, suivi séparément dans
**Linear PHO-6** ; PHO-5 clôture la recette logicielle seulement. Aucun serveur
SFTP/SMB n'est installé/activé ni implicitement autorisé. Le workflow Linear ne
possède pas de statut Blocked : PHO-6 reste Backlog avec blocage explicite dans
son titre/description, SUIVI gardant le statut de référence BLOQUÉ.

J4 physique et essais Android/USB/codecs/performance restent **REPORTÉS**, non
réussis. CI du code affc923 : **47308666354 success**, notamment rsync réel requis
puis pytest success. Aucune nouvelle exécution de tests n'est revendiquée pour
la seule modification documentaire de décision. Version runtime0.2.0 inchangée ;
pas de tag/release v0.3, fusion main, déploiement ni ouverture de Phase4 implicites.
