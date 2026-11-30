# PhoneNAS

Panneau web de supervision, d'optimisation et de stockage pour transformer un
téléphone Android (Google Pixel 2 XL sous Termux) en mini-serveur / NAS personnel.

- **Cahier des charges** : [`CAHIER_DES_CHARGES_PhoneNAS.md`](./CAHIER_DES_CHARGES_PhoneNAS.md) (v1.0)
- **Suivi du projet** (checklist, journal, décisions, risques) : [`SUIVI_PROJET.md`](./SUIVI_PROJET.md)
- **État d'avancement** : Phase 0 — Cadrage et faisabilité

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
