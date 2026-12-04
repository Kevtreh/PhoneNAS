"""Lecture média Range : capacité HttpOnly 60s limitée à un fichier/session, jamais en URL."""

import os
import secrets
from datetime import UTC, datetime

import jwt
from fastapi import APIRouter, HTTPException, Request, Response
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, ConfigDict, Field

from app import nas, nas_fs
from app.core import auth
from app.core.auth import CurrentUser
from app.core.config import settings
from app.core.database import LoginSession, Session, User
from app.nas_shares import fingerprint

router = APIRouter(prefix="/api/v1/nas/media", tags=["nas-media"])
COOKIE = "nas_media"
COOKIE_PATH = "/api/v1/nas/media/stream"


def sniff(header: bytes) -> str:
    if header.startswith(b"OggS"):
        return "audio/ogg"
    if len(header) >= 12 and header[:4] == b"RIFF" and header[8:12] == b"WAVE":
        return "audio/wav"
    if len(header) >= 12 and header[4:8] == b"ftyp":
        return "video/mp4"
    raise HTTPException(415, "Média non pris en charge (Ogg, WAV, MP4)")


class Grant(BaseModel):
    model_config = ConfigDict(extra="forbid")
    root: str = Field(max_length=32)
    path: str = Field(max_length=1024)


@router.post("/grant")
async def grant(
    body: Grant, user: CurrentUser, request: Request, response: Response
) -> dict[str, object]:
    target = nas.root_path(body.root)
    async with nas.guarded(), nas.lock:
        folder, name = nas.parent(body.path)
        with nas_fs.directory(target, user.id, folder) as home:
            fd = nas_fs.regular(home, name)
            try:
                media = sniff(os.pread(fd, 16, 0))
                identity = fingerprint(home, fd, target)
            finally:
                os.close(fd)
        await nas.audit(user, "nas.download", body.root, "requested")
        # CurrentUser a déjà validé ce bearer ; revérification signée pour récupérer sid/exp.
        original = request.headers.get("authorization", "").split(" ", 1)[-1]
        try:
            claims = jwt.decode(
                original,
                auth.signing_key,
                algorithms=["HS256"],
                issuer="phonenas",
                audience="phonenas",
            )
        except jwt.InvalidTokenError:
            raise HTTPException(401, "Session expirée ; reconnecter") from None
        now = int(datetime.now(UTC).timestamp())
        expires = min(now + 60, int(claims["exp"]))
        resource = secrets.token_hex(16)  # Identifiant public non autorisant, pas un jeton d'accès.
        capability = jwt.encode(
            {
                "sub": str(user.id),
                "sid": claims["sid"],
                "iat": now,
                "exp": expires,
                "iss": "phonenas",
                "aud": "phonenas-media",
                "type": "nas-media",
                "resource": resource,
                "root": body.root,
                "path": body.path,
                "fingerprint": identity,
                "media": media,
            },
            auth.signing_key,
            algorithm="HS256",
        )
        response.set_cookie(
            COOKIE,
            capability,
            max_age=max(0, expires - now),
            httponly=True,
            secure=settings.env == "production",
            samesite="strict",
            path=COOKIE_PATH,
        )
        response.headers["Cache-Control"] = "no-store"
        return {
            "url": f"{COOKIE_PATH}/{resource}",
            "type": media,
            "expires_in": max(0, expires - now),
        }


@router.api_route("/stream/{resource}", methods=["GET", "HEAD"])
async def stream(resource: str, request: Request) -> StreamingResponse:
    if not settings.nas_enabled:
        raise HTTPException(403, "NAS désactivé")
    try:
        claims = jwt.decode(
            request.cookies.get(COOKIE, ""),
            auth.signing_key,
            algorithms=["HS256"],
            issuer="phonenas",
            audience="phonenas-media",
            options={
                "require": [
                    "sub",
                    "sid",
                    "iat",
                    "exp",
                    "type",
                    "resource",
                    "root",
                    "path",
                    "fingerprint",
                    "media",
                ]
            },
        )
        if (
            claims["type"] != "nas-media"
            or claims["resource"] != resource
            or claims["media"] not in {"audio/ogg", "audio/wav", "video/mp4"}
        ):
            raise ValueError("Grant invalide")
        async with Session() as db:
            session = await db.get(LoginSession, claims["sid"])
            user = await db.get(User, int(claims["sub"]))
            if (
                not session
                or session.revoked
                or not user
                or not user.is_active
                or session.user_id != user.id
                or session.mfa_policy != auth.mfa_policy(user.id)
                or session.expires_at.replace(tzinfo=UTC) <= datetime.now(UTC)
            ):
                raise ValueError("Session révoquée")
    except (jwt.InvalidTokenError, ValueError, TypeError, KeyError):
        raise HTTPException(401, "Aperçu expiré ou session révoquée ; rouvrir l'aperçu") from None
    target = nas.root_path(claims["root"])
    async with nas.guarded(), nas.lock:
        folder, name = nas.parent(claims["path"])
        with nas_fs.directory(target, user.id, folder) as home:
            fd = nas_fs.regular(home, name)
            try:
                if fingerprint(home, fd, target) != claims["fingerprint"]:
                    raise HTTPException(409, "Média modifié ; rouvrir l'aperçu")
            finally:
                os.close(fd)
        # Même verrou NAS jusqu'à ouverture du flux ; pas de remplacement concurrent par l'API.
        result = await nas.download(user, request, claims["root"], claims["path"])
        result.headers["Content-Type"] = claims["media"]
        result.headers["Content-Disposition"] = 'inline; filename="media.bin"'
        result.headers["Referrer-Policy"] = "no-referrer"
        result.headers["Cross-Origin-Resource-Policy"] = "same-origin"
        result.headers["Content-Security-Policy"] = "default-src 'none'; sandbox"
        return result
