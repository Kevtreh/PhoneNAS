"""Application FastAPI — squelette Phase 0.

Les routes complètes (auth, /system/*, /services…) sont implémentées en
Phase 1. Seul un endpoint minimal est exposé pour la CI et la vérification
de déploiement.
"""

from fastapi import FastAPI

__version__ = "0.0.1"

app = FastAPI(
    title="PhoneNAS",
    version=__version__,
    docs_url="/api/v1/docs",
    openapi_url="/api/v1/openapi.json",
)


@app.get("/api/v1/health", tags=["meta"])
def health() -> dict[str, str]:
    """Santé minimale du service (public)."""
    return {"status": "ok", "version": __version__}
