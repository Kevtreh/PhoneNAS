"""API PhoneNAS : authentification, comptes et supervision protégée."""

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from sqlalchemy.exc import SQLAlchemyError

from app.advisory import router as advisory_router
from app.alert_rules import router as alert_rules_router
from app.audit import router as audit_router
from app.auto_repair import router as auto_repair_router
from app.automations import router as automations_router
from app.cleanup import router as cleanup_router
from app.core.auth import router
from app.core.config import settings
from app.custom_checks import router as checks_router
from app.maintenance_mode import router as maintenance_mode_router
from app.monitoring import lifespan
from app.monitoring import router as monitoring_router
from app.nas import router as nas_router
from app.nas_backups import router as backups_router
from app.nas_media import router as media_router
from app.nas_shares import router as shares_router
from app.nas_uploads import router as uploads_router
from app.nas_webdav import router as dav_router
from app.notification_tests import router as notification_tests_router
from app.power import router as power_router
from app.process_advice import router as process_advice_router
from app.scheduler import router as scheduler_router
from app.security_headers import SecurityHeaders
from app.service_actions import router as actions_router
from app.service_logs import router as logs_router
from app.service_ports import router as ports_router
from app.services import router as services_router
from app.users import router as users_router

if settings.env == "production" and len(settings.secret_key) < 32:
    raise RuntimeError("PHONENAS_SECRET_KEY doit contenir au moins 32 caractères")

__version__ = "0.2.0"

app = FastAPI(
    title="PhoneNAS",
    lifespan=lifespan,
    version=__version__,
    docs_url=None if settings.env == "production" else "/api/v1/docs",
    redoc_url=None,
    openapi_url="/api/v1/openapi.json",
)


app.add_middleware(SecurityHeaders)

app.include_router(router)
app.include_router(audit_router)
app.include_router(users_router)
app.include_router(monitoring_router)
app.include_router(services_router)
app.include_router(actions_router)
app.include_router(cleanup_router)
app.include_router(logs_router)
app.include_router(power_router)
app.include_router(scheduler_router)
app.include_router(alert_rules_router)
app.include_router(auto_repair_router)
app.include_router(maintenance_mode_router)
app.include_router(notification_tests_router)
app.include_router(automations_router)


@app.get("/api/v1/health", tags=["meta"])
def health() -> dict[str, str]:
    """Santé minimale du service (public)."""
    return {"status": "ok", "version": __version__}


@app.exception_handler(RequestValidationError)
async def validation_error(request: Request, exc: RequestValidationError) -> JSONResponse:
    # FastAPI inclut normalement l'input invalide : ne jamais réémettre un secret.
    return JSONResponse(
        status_code=422,
        content={
            "detail": [
                {
                    "loc": [error["loc"][0]]
                    if error["loc"]
                    and error["loc"][0] in {"body", "query", "path", "header", "cookie"}
                    else ["request"],
                    "type": error["type"],
                    "msg": "Champ invalide",
                }
                for error in exc.errors()
            ]
        },
    )


@app.exception_handler(SQLAlchemyError)
async def database_error(request: Request, exc: SQLAlchemyError) -> JSONResponse:
    # Les exceptions ORM peuvent contenir SQL et paramètres (hash, jetons hachés).
    # Gestion explicite : aucune trace/exception brute renvoyée ou journalisée ici.
    return JSONResponse(status_code=503, content={"detail": "Stockage temporairement indisponible"})


app.include_router(ports_router)

app.include_router(checks_router)

app.include_router(advisory_router)
app.include_router(process_advice_router)

app.include_router(nas_router)

app.include_router(uploads_router)

app.include_router(shares_router)

app.include_router(dav_router)

app.include_router(backups_router)

app.include_router(media_router)
