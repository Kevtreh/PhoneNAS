"""Durcissement HTTP sans buffering de flux ni confiance dans un header proxy arbitraire."""

from starlette.datastructures import MutableHeaders
from starlette.types import ASGIApp, Message, Receive, Scope, Send

from app.core.config import settings


class SecurityHeaders:
    def __init__(self, app: ASGIApp) -> None:
        self.app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        async def secured(message: Message) -> None:
            if message["type"] == "http.response.start":
                headers = MutableHeaders(scope=message)
                headers.setdefault("X-Content-Type-Options", "nosniff")
                headers.setdefault("X-Frame-Options", "DENY")
                headers.setdefault("Referrer-Policy", "no-referrer")
                headers.setdefault(
                    "Permissions-Policy",
                    "camera=(), microphone=(), geolocation=(), usb=(), payment=()",
                )
                headers.setdefault("Cache-Control", "no-store")
                if scope.get("path") == "/api/v1/docs" and settings.env != "production":
                    # Swagger existant : scripts tiers autorisés en développement seulement.
                    policy = (
                        "default-src 'none'; script-src https://cdn.jsdelivr.net 'unsafe-inline'; "
                        "style-src https://cdn.jsdelivr.net 'unsafe-inline'; "
                        "img-src https://fastapi.tiangolo.com data:; connect-src 'self'; "
                        "frame-ancestors 'none'; base-uri 'none'"
                    )
                else:
                    policy = (
                        "default-src 'none'; frame-ancestors 'none'; "
                        "base-uri 'none'; form-action 'none'"
                    )
                headers.setdefault("Content-Security-Policy", policy)
                if settings.env == "production" and scope.get("scheme") == "https":
                    headers.setdefault("Strict-Transport-Security", "max-age=15552000")
            await send(message)

        await self.app(scope, receive, secured)
