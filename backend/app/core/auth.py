"""Authentification : Argon2id, refresh rotatif, révocation immédiate côté serveur."""

import asyncio
import hashlib
import secrets
import time
from collections import OrderedDict
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from datetime import UTC, datetime, timedelta
from typing import Annotated

import jwt
import pyotp
from argon2 import PasswordHasher
from argon2.exceptions import VerificationError
from argon2.low_level import Type
from fastapi import APIRouter, Depends, HTTPException, Request, Response
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pydantic import BaseModel, Field
from sqlalchemy import select, update

from app.core.config import settings
from app.core.database import Audit, LoginSession, Session, User

router = APIRouter(prefix="/api/v1/auth", tags=["auth"])
hasher = PasswordHasher(time_cost=2, memory_cost=19456, parallelism=1, type=Type.ID)
# Secret éphémère en développement ; obligatoire et stable en production.
signing_key = settings.secret_key or secrets.token_urlsafe(48)
bearer = HTTPBearer(auto_error=False)
failures: OrderedDict[str, tuple[int, float]] = OrderedDict()
pending_logins: dict[str, int] = {}
hash_slots = asyncio.Semaphore(2)
dummy_hash = hasher.hash(secrets.token_urlsafe(32))


class Credentials(BaseModel):
    username: str = Field(min_length=1, max_length=64, pattern=r"^[a-zA-Z0-9_.-]+$")
    password: str = Field(min_length=1, max_length=256, repr=False)
    otp: str = Field(default="", max_length=6, pattern=r"^(|[0-9]{6})$", repr=False)


class LoginCredentials(Credentials):
    remember_me: bool = False


class Identity(BaseModel):
    id: int
    username: str
    role: str


def digest(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


def mfa_policy(user_id: int) -> str:
    seed = settings.totp_secrets.get(user_id)
    return digest("totp:" + seed.get_secret_value()) if seed else ""


def access(user: User, session_id: str) -> str:
    now = datetime.now(UTC)
    return jwt.encode(
        {
            "sub": str(user.id),
            "sid": session_id,
            "type": "access",
            "iat": now,
            "exp": now + timedelta(minutes=settings.access_token_ttl_min),
            "iss": "phonenas",
            "aud": "phonenas",
        },
        signing_key,
        algorithm="HS256",
    )


def set_refresh(response: Response, token: str, remember_me: bool = False) -> None:
    response.set_cookie(
        "refresh",
        token,
        httponly=True,
        secure=settings.env == "production",
        samesite="strict",
        path="/api/v1/auth",
        max_age=settings.refresh_token_ttl_days * 86400 if remember_me else None,
    )
    response.headers["Cache-Control"] = "no-store"


async def current_user(
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer)],
) -> User:
    try:
        if credentials is None:
            raise ValueError
        claims = jwt.decode(
            credentials.credentials,
            signing_key,
            algorithms=["HS256"],
            issuer="phonenas",
            audience="phonenas",
            options={"require": ["exp", "iat", "sub", "sid", "type"]},
        )
        if claims["type"] != "access" or int(claims["exp"]) - int(claims["iat"]) > 900:
            raise ValueError
        async with Session() as db:
            session = await db.get(LoginSession, claims["sid"])
            user = await db.get(User, int(claims["sub"]))
            if (
                not session
                or session.revoked
                or not user
                or not user.is_active
                or session.user_id != user.id
                or session.mfa_policy != mfa_policy(user.id)
                or session.expires_at.replace(tzinfo=UTC) <= datetime.now(UTC)
            ):
                raise ValueError
            return user
    except (jwt.InvalidTokenError, ValueError, TypeError, KeyError):
        raise HTTPException(401, "Authentification requise") from None


CurrentUser = Annotated[User, Depends(current_user)]


def require_admin(user: CurrentUser) -> User:
    if user.role != "admin":
        raise HTTPException(403, "Rôle administrateur requis")
    return user


@asynccontextmanager
async def login_admission(keys: list[str]) -> AsyncIterator[None]:
    # Admission sans await : compteur réservé avant lecture DB et calcul Argon2.
    # 16 requêtes simultanées au maximum (deux clés par requête), 5 par IP/compte.
    now = time.monotonic()
    if sum(pending_logins.values()) >= 32 or any(
        (failures.get(key, (0, 0))[0] if now - failures.get(key, (0, 0))[1] < 900 else 0)
        + pending_logins.get(key, 0)
        >= 5
        for key in keys
    ):
        raise HTTPException(429, "Réessayer plus tard", headers={"Retry-After": "900"})
    for key in keys:
        pending_logins[key] = pending_logins.get(key, 0) + 1
    try:
        yield
    finally:
        for key in keys:
            count = pending_logins[key] - 1
            if count:
                pending_logins[key] = count
            else:
                pending_logins.pop(key, None)


@router.post("/login")
async def login(body: LoginCredentials, request: Request, response: Response) -> dict[str, str]:
    ip = request.client.host if request.client else "unknown"
    keys = [digest("ip:" + ip), digest("user:" + body.username)]
    now = time.monotonic()
    if any(failures.get(k, (0, 0))[0] >= 5 and now - failures[k][1] < 900 for k in keys):
        raise HTTPException(429, "Réessayer plus tard", headers={"Retry-After": "900"})
    async with login_admission(keys), Session() as db:
        user = await db.scalar(select(User).where(User.username == body.username))
        valid: bool
        try:
            async with hash_slots:
                valid = await asyncio.to_thread(
                    hasher.verify, user.password_hash if user else dummy_hash, body.password
                )
        except VerificationError:
            valid = False
        if user:
            await db.refresh(user)
        required = bool(user and settings.totp_secrets.get(user.id))
        counter: int | None = None
        if valid and user and user.is_active and required:
            seed = settings.totp_secrets[user.id].get_secret_value()
            current = int(time.time()) // 30
            matches = [
                candidate
                for candidate in range(current - 1, current + 2)
                if secrets.compare_digest(pyotp.TOTP(seed).at(candidate * 30), body.otp)
            ]
            if matches:
                candidate = max(matches)
                counter = await db.scalar(
                    update(User)
                    .where(
                        User.id == user.id, User.is_active.is_(True), User.totp_counter < candidate
                    )
                    .values(totp_counter=candidate)
                    .returning(User.totp_counter)
                )
            valid = counter is not None
        if not valid or not user or not user.is_active:
            for key in keys:
                count, ts = failures.get(key, (0, now))
                failures[key] = (count + 1 if now - ts < 900 else 1, now)
                failures.move_to_end(key)
            while len(failures) > 4096:
                failures.popitem(last=False)
            db.add(Audit(action="login", status="denied", user_id=user.id if user else None, ip=ip))
            await db.commit()
            raise HTTPException(401, "Identifiants invalides")
        token, sid = secrets.token_urlsafe(48), secrets.token_hex(24)
        db.add(
            LoginSession(
                id=sid,
                user_id=user.id,
                token_hash=digest(token),
                mfa_policy=mfa_policy(user.id),
                remember_me=body.remember_me,
                expires_at=datetime.now(UTC) + timedelta(days=settings.refresh_token_ttl_days),
            )
        )
        db.add(Audit(action="login", status="ok", user_id=user.id, ip=ip))
        await db.commit()
        # Un login réussi sur un compte ne blanchit pas les échecs IP des autres comptes.
        failures.pop(keys[1], None)
        set_refresh(response, token, body.remember_me)
        return {"access_token": access(user, sid), "token_type": "bearer"}


@router.post("/refresh")
async def refresh(request: Request, response: Response) -> dict[str, str]:
    token = request.cookies.get("refresh", "")
    async with Session() as db:
        session = await db.scalar(
            select(LoginSession).where(LoginSession.token_hash == digest(token))
        )
        if (
            not session
            or session.revoked
            or session.expires_at.replace(tzinfo=UTC) <= datetime.now(UTC)
        ):
            raise HTTPException(401, "Session expirée")
        user = await db.get(User, session.user_id)
        if not user or not user.is_active or session.mfa_policy != mfa_policy(user.id):
            raise HTTPException(401, "Session expirée")
        new_token = secrets.token_urlsafe(48)
        result = await db.execute(
            update(LoginSession)
            .where(
                LoginSession.id == session.id,
                LoginSession.token_hash == digest(token),
                LoginSession.revoked.is_(False),
            )
            .values(token_hash=digest(new_token))
        )
        if result.rowcount != 1:  # type: ignore[attr-defined]
            raise HTTPException(401, "Session expirée")
        await db.commit()
        set_refresh(response, new_token, session.remember_me)
        return {"access_token": access(user, session.id), "token_type": "bearer"}


@router.post("/logout", status_code=204)
async def logout(request: Request, response: Response, user: CurrentUser) -> None:
    # Révocation de toutes les sessions du compte : aucun access token ne survit au logout.
    async with Session() as db:
        await db.execute(
            update(LoginSession).where(LoginSession.user_id == user.id).values(revoked=True)
        )
        db.add(
            Audit(
                action="logout",
                status="ok",
                user_id=user.id,
                ip=request.client.host if request.client else None,
            )
        )
        await db.commit()
    response.delete_cookie("refresh", path="/api/v1/auth")


@router.get("/me", response_model=Identity)
async def me(user: CurrentUser) -> Identity:
    return Identity(id=user.id, username=user.username, role=user.role)


@router.get("/sessions")
async def sessions(user: CurrentUser, request: Request) -> dict[str, object]:
    credentials = request.headers.get("authorization", "").split(" ", 1)[-1]
    try:
        claims = jwt.decode(
            credentials, signing_key, algorithms=["HS256"], issuer="phonenas", audience="phonenas"
        )
    except jwt.InvalidTokenError:
        raise HTTPException(401, "Session expirée") from None
    async with Session() as db:
        rows = await db.scalars(
            select(LoginSession)
            .where(
                LoginSession.user_id == user.id,
                LoginSession.revoked.is_(False),
                LoginSession.expires_at > datetime.now(UTC),
            )
            .order_by(LoginSession.expires_at.desc())
            .limit(100)
        )
        return {
            "items": [
                {"id": row.id, "expires_at": row.expires_at, "current": row.id == claims["sid"]}
                for row in rows
            ],
            "limit": 100,
        }


@router.delete("/sessions/{session_id}", status_code=204)
async def revoke_session(session_id: str, user: CurrentUser, request: Request) -> None:
    async with Session() as db:
        row = await db.get(LoginSession, session_id)
        if not row or row.user_id != user.id:
            raise HTTPException(404, "Session absente")
        row.revoked = True
        db.add(
            Audit(
                user_id=user.id,
                action="session.revoke",
                target=f"session:{row.id}",
                status="ok",
                ip=request.client.host if request.client else None,
            )
        )
        await db.commit()
