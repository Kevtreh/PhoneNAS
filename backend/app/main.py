"""Application FastAPI — squelette Phase 0.

Les routes complètes (auth, /system/*, /services…) sont implémentées en
Phase 1. Seul un endpoint minimal est exposé pour la CI et la vérification
de déploiement.
"""

from fastapi import FastAPI

from app.core.auth import router
from app.core.config import settings
from app.monitoring import lifespan
from app.monitoring import router as monitoring_router

if settings.env == "production" and len(settings.secret_key) < 32:
    raise RuntimeError("PHONENAS_SECRET_KEY doit contenir au moins 32 caractères")

__version__ = "0.0.1"

app = FastAPI(
    title="PhoneNAS",
    lifespan=lifespan,
    version=__version__,
    docs_url="/api/v1/docs",
    openapi_url="/api/v1/openapi.json",
)


app.include_router(router)
app.include_router(monitoring_router)


@app.get("/api/v1/health", tags=["meta"])
def health() -> dict[str, str]:
    """Santé minimale du service (public)."""
    return {"status": "ok", "version": __version__}
