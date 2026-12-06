# PhoneNAS

Panneau web de supervision, d'optimisation et de stockage pour transformer un
téléphone Android (Google Pixel 2 XL sous Termux) en mini-serveur / NAS personnel.

- **Cahier des charges** : [`CAHIER_DES_CHARGES_PhoneNAS.md`](./CAHIER_DES_CHARGES_PhoneNAS.md) (v1.0)
- **Suivi du projet** (checklist, journal, décisions, risques) : [`SUIVI_PROJET.md`](./SUIVI_PROJET.md)
- **État d'avancement** : application opérationnelle en développement (phase4) ; démo statique mock multi-modules déployée, avec FR/EN, PDF et PWA limitée. Aucune validation Android/KPI matériels déduite. Voir SUIVI_PROJET.md pour les preuves et réserves.
- **Recette Phase 2** : [`docs/RECETTE_PHASE2.md`](./docs/RECETTE_PHASE2.md)

## Structure

```
backend/    API FastAPI (Python 3.11+) · providers système (android/linux)
frontend/   Interface React + TypeScript (Vite)
deploy/     Déploiement Termux/runit/nginx, scripts de faisabilité
docs/       Documentation (faisabilité, installation, exploitation, sécurité)
```

## Démarrage développement (PC)

```bash
cd backend && python3 -m venv .venv && . .venv/bin/activate
pip install -e ".[dev]"
pytest
cd ../frontend && npm ci && npm run dev
```

Le déploiement sur le téléphone se fait en Phase 1 (voir `deploy/termux/` et
`docs/FAISABILITE_TERMUX.md`).

## Sécurité

Aucun secret dans ce dépôt. Copier `.env.example` → `.env` et
`config.example.toml` → `config.toml` (permissions `600`).


## Démonstration en données fictives

**https://phonenas-mock-demo.vercel.app** — aucun compte requis ni NAS/routeur réel.

- FR/EN : bouton de langue, données prédéfinies traduites ; noms saisis conservés.
- Fichiers → Documents : exemple PDF avec aperçu/alternative texte/téléchargement.
- Réseau : sessions/vouchers/abonnés interactifs en mémoire et export CSV ; rapport PDF à instantané mock actualisable et e-mail **simulé**, aucun message envoyé.
- PWA : installation si proposée par le navigateur ; hors-ligne limité à la démo
  statique après premier chargement en ligne et précache réussi. Aucun fichier
  personnel mis en cache. Mise à jour volontaire avec rechargement.

L'état mock et la langue sont réinitialisés au rechargement. Pas de preuve
physique Android/iOS revendiquée. Procédure/architecture/recette/rollback PWA :
[docs/DEMO_MOCK.md](docs/DEMO_MOCK.md). Ne pas utiliser cette démo pour administrer
un téléphone réel ni déployer son service worker sur une origine NAS sensible.

### Améliorations de la démo mock

État consolidé et limites : [recette des lots restants](docs/RECETTE_LOTS_RESTANTS.md).
Périmètre complet : [plan des améliorations](docs/PLAN_AMELIORATIONS.md).
Les preuves et statuts restent dans [SUIVI_PROJET.md](SUIVI_PROJET.md).

Finition du périmètre d’implémentation mock (livré, sans intégration réelle) :
[clôture et réserves de validation](docs/CLOTURE_IMPLEMENTATION_MOCK.md).

## Paquet téléphone connecté (sans démo)

La procédure dédiée est [Installation téléphone connecté](docs/INSTALLATION_TELEPHONE_CONNECTE.md).
`npm run build:phone` isole l’interface API réelle ; `scripts/phone_release.py` assemble
une archive allowlistée et vérifiable, sans mocks, service worker, base ni secrets.
Démo enrichie et fixtures restent dans Git seulement. Préparé n’est pas validé sur Android.
