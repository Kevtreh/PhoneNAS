"""Profils internes à PhoneNAS : cadence et suspension des tâches lourdes."""

import asyncio
import math
from dataclasses import dataclass
from typing import Annotated, Literal

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import select, update

from app.core.auth import CurrentUser
from app.core.database import Audit, PowerProfile, Session, User
from app.service_actions import operator

router = APIRouter(prefix="/api/v1/maintenance/power", tags=["maintenance"])
Names = Literal["performance", "balanced", "eco"]
Operator = Annotated[User, Depends(operator)]
lock = asyncio.Lock()


@dataclass
class Policy:
    name: str = "balanced"
    interval_s: int = 10
    pause_heavy: bool = False
    thermal_limit_c: float = 60

    def apply(self, row: PowerProfile) -> None:
        self.name = row.name
        self.interval_s = row.interval_s
        self.pause_heavy = row.pause_heavy
        self.thermal_limit_c = row.thermal_limit_c


policy = Policy()


class ProfileSettings(BaseModel):
    model_config = ConfigDict(extra="forbid")
    interval_s: int = Field(ge=5, le=60)
    pause_heavy: bool
    thermal_limit_c: float = Field(ge=40, le=90, allow_inf_nan=False)


class ProfileView(ProfileSettings):
    model_config = ConfigDict(extra="forbid", from_attributes=True)
    name: str
    is_active: bool


async def load_policy() -> None:
    async with Session() as db:
        active = list(
            await db.scalars(select(PowerProfile).where(PowerProfile.is_active.is_(True)))
        )
        if len(active) > 1:
            raise RuntimeError("Plusieurs profils actifs : corriger la configuration")
        if active:
            policy.apply(active[0])


def heavy_allowed() -> bool:
    if policy.pause_heavy:
        return False
    from app.monitoring import collector

    if collector.history:
        temperature = (collector.history[-1].metrics.get("thermal") or {}).get("max_celsius")
        if isinstance(temperature, (float, int)) and math.isfinite(temperature):
            return temperature < policy.thermal_limit_c
    # Absence de mesure != température à zéro. Pas de garantie thermique en ce cas.
    return True


@router.get("", response_model=list[ProfileView])
async def profiles(user: CurrentUser) -> list[ProfileView]:
    async with Session() as db:
        rows = await db.scalars(select(PowerProfile).order_by(PowerProfile.name))
        return [ProfileView.model_validate(row) for row in rows]


async def mutate(
    name: str, user_id: int, ip: str | None, changes: ProfileSettings | None = None
) -> ProfileView:
    async with lock, Session() as db:
        actor = await db.get(User, user_id)
        if not actor or not actor.is_active or actor.role not in {"admin", "operator"}:
            raise HTTPException(403, "Droits opérateur requis")
        row = await db.get(PowerProfile, name)
        if row is None:
            raise HTTPException(404, "Profil absent ; appliquer les migrations")
        if changes is None:
            await db.execute(update(PowerProfile).values(is_active=False))
            row.is_active = True
        else:
            row.interval_s = changes.interval_s
            row.pause_heavy = changes.pause_heavy
            row.thermal_limit_c = changes.thermal_limit_c
        db.add(
            Audit(
                user_id=user_id,
                action="power.activate" if changes is None else "power.update",
                target=f"profile:{name}",
                status="ok",
                ip=ip,
            )
        )
        await db.commit()
        if row.is_active:
            policy.apply(row)
        return ProfileView.model_validate(row)


@router.post("/{name}/activate", response_model=ProfileView)
async def activate(name: Names, user: Operator, request: Request) -> ProfileView:
    return await mutate(name, user.id, request.client.host if request.client else None)


@router.put("/{name}", response_model=ProfileView)
async def customize(
    name: Names, body: ProfileSettings, user: Operator, request: Request
) -> ProfileView:
    return await mutate(name, user.id, request.client.host if request.client else None, body)
