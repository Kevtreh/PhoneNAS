"""API PhoneNAS : authentification, comptes et supervision protégée."""

from fastapi import FastAPI

from app.audit import router as audit_router
from app.core.auth import router
from app.core.config import settings
from app.monitoring import lifespan
from app.monitoring import router as monitoring_router
from app.service_actions import router as actions_router
from app.services import router as services_router
from app.users import router as users_router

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
app.include_router(audit_router)
app.include_router(users_router)
app.include_router(monitoring_router)
app.include_router(services_router)
app.include_router(actions_router)


@app.get("/api/v1/health", tags=["meta"])
def health() -> dict[str, str]:
    """Santé minimale du service (public)."""
    return {"status": "ok", "version": __version__}
