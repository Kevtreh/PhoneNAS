"""Comptes administrés exclusivement par admin, pas d'inscription publique."""

import asyncio
from typing import Annotated, Literal

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import select, update
from sqlalchemy.exc import IntegrityError

from app.core.auth import Credentials, hash_slots, hasher, require_admin
from app.core.database import Audit, LoginSession, Session, User

router = APIRouter(prefix="/api/v1/users", tags=["users"])
Admin = Annotated[User, Depends(require_admin)]
# Processus unique imposé pour ce MVP ; revalidation des droits à l'intérieur du verrou.
write_lock = asyncio.Lock()
Role = Literal["admin", "operator", "reader"]


class UserView(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    username: str
    role: Role
    is_active: bool


class UserCreate(Credentials):
    password: str = Field(min_length=12, max_length=256, repr=False)
    role: Role = "reader"


class UserUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")
    role: Role | None = None
    is_active: bool | None = None
    password: str | None = Field(default=None, min_length=12, max_length=256, repr=False)


@router.get("", response_model=list[UserView])
async def list_users(admin: Admin, offset: int = Query(0, ge=0)) -> list[UserView]:
    async with Session() as db:
        users = await db.scalars(select(User).order_by(User.id).offset(offset).limit(100))
        return [UserView.model_validate(user) for user in users]


@router.post("", response_model=UserView, status_code=201)
async def create_user(body: UserCreate, admin: Admin, request: Request) -> UserView:
    async with hash_slots:
        password_hash = await asyncio.to_thread(hasher.hash, body.password)
    async with write_lock, Session() as db:
        actor = await db.get(User, admin.id)
        if not actor or actor.role != "admin" or not actor.is_active:
            raise HTTPException(403, "Droits administrateur requis")
        user = User(
            username=body.username, password_hash=password_hash, role=body.role, is_active=True
        )
        db.add(user)
        try:
            await db.flush()
            db.add(
                Audit(
                    user_id=admin.id,
                    action="users.create",
                    status="ok",
                    target=f"user:{user.id}",
                    ip=request.client.host if request.client else None,
                )
            )
            await db.commit()
        except IntegrityError:
            await db.rollback()
            raise HTTPException(409, "Compte déjà existant") from None
        return UserView.model_validate(user)


@router.patch("/{user_id}", response_model=UserView)
async def change_user(user_id: int, body: UserUpdate, admin: Admin, request: Request) -> UserView:
    if user_id == admin.id and (body.is_active is False or body.role not in (None, "admin")):
        raise HTTPException(409, "Impossible de retirer vos propres droits administrateur")
    password_hash = None
    if body.password is not None:
        async with hash_slots:
            password_hash = await asyncio.to_thread(hasher.hash, body.password)
    async with write_lock, Session() as db:
        actor = await db.get(User, admin.id)
        if not actor or actor.role != "admin" or not actor.is_active:
            raise HTTPException(403, "Droits administrateur requis")
        user = await db.get(User, user_id)
        if not user:
            raise HTTPException(404, "Compte absent")
        if body.role is not None:
            user.role = body.role
        if body.is_active is not None:
            user.is_active = body.is_active
        if password_hash is not None:
            user.password_hash = password_hash
        # Même un changement de rôle invalide les jetons déjà distribués.
        await db.execute(
            update(LoginSession).where(LoginSession.user_id == user.id).values(revoked=True)
        )
        db.add(
            Audit(
                user_id=admin.id,
                action="users.update",
                status="ok",
                target=f"user:{user.id}",
                ip=request.client.host if request.client else None,
            )
        )
        await db.commit()
        return UserView.model_validate(user)
