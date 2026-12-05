"""Profils internes à PhoneNAS : cadence et suspension des tâches lourdes."""

import asyncio
import math
from dataclasses import dataclass
from typing import Annotated, Literal

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, ConfigDict, Field, field_validator
from sqlalchemy import select, update

from app.core.auth import CurrentUser
from app.core.config import settings
from app.core.database import Audit, MaintenanceState, PowerProfile, Session, User
from app.providers.android import ServiceProvider, parse_service
from app.service_actions import actions, operator

router = APIRouter(prefix="/api/v1/maintenance/power", tags=["maintenance"])
Names = Literal["performance", "balanced", "eco"]
Operator = Annotated[User, Depends(operator)]
lock = asyncio.Lock()


@dataclass
class Policy:
    name: str = "balanced"
    interval_s: int = 10
    workers: int = 4
    pause_heavy: bool = False
    thermal_limit_c: float = 60

    def apply(self, row: PowerProfile) -> None:
        self.name = row.name
        self.interval_s = row.interval_s
        self.workers = row.workers
        self.pause_heavy = row.pause_heavy
        self.thermal_limit_c = row.thermal_limit_c


policy = Policy()


class ProfileSettings(BaseModel):
    workers: int = Field(default=4, ge=1, le=8)
    service_states: dict[str, Literal["up", "down"]] = Field(default_factory=dict, max_length=8)

    @field_validator("service_states")
    @classmethod
    def allowed_services(
        cls, value: dict[str, Literal["up", "down"]]
    ) -> dict[str, Literal["up", "down"]]:
        ServiceProvider(tuple(value))
        return value

    model_config = ConfigDict(extra="forbid")
    interval_s: int = Field(ge=5, le=60)
    pause_heavy: bool
    thermal_limit_c: float = Field(ge=40, le=90, allow_inf_nan=False)


class ProfileView(ProfileSettings):
    model_config = ConfigDict(extra="forbid", from_attributes=True)
    name: str
    is_active: bool
    version: int


async def load_policy() -> None:
    async with Session() as db:
        active = list(
            await db.scalars(select(PowerProfile).where(PowerProfile.is_active.is_(True)))
        )
        if len(active) > 1:
            raise RuntimeError("Plusieurs profils actifs : corriger la configuration")
        if active:
            policy.apply(active[0])


def heavy_allowed(*, ignore_maintenance: bool = False) -> bool:
    from app.maintenance_mode import state

    if (state.enabled and not ignore_maintenance) or policy.pause_heavy:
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
    name: str,
    user_id: int,
    ip: str | None,
    changes: ProfileSettings | None = None,
    *,
    admin_only: bool = False,
    automatic: bool = False,
) -> ProfileView:
    async with lock, Session() as db:
        actor = await db.get(User, user_id)
        if (
            not actor
            or not actor.is_active
            or actor.role not in {"admin", "operator"}
            or (admin_only and actor.role != "admin")
        ):
            raise HTTPException(403, "Droits opérateur requis")
        mode = await db.get(MaintenanceState, 1) if automatic else None
        if mode and mode.enabled:
            raise HTTPException(423, "Automatisation suspendue en maintenance")
        row = await db.get(PowerProfile, name)
        if row is None:
            raise HTTPException(404, "Profil absent ; appliquer les migrations")
        if changes is None:
            await db.execute(update(PowerProfile).values(is_active=False))
            row.is_active = True
        else:
            if not set(changes.service_states).issubset(settings.managed_services):
                raise HTTPException(422, "Service hors liste blanche")
            row.workers = changes.workers
            row.service_states = dict(changes.service_states)
            row.interval_s = changes.interval_s
            row.pause_heavy = changes.pause_heavy
            row.thermal_limit_c = changes.thermal_limit_c
        row.version += 1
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


@router.get("/catalog")
async def service_catalog(user: Operator) -> dict[str, object]:
    return {"items": list(settings.managed_services), "enabled": settings.service_actions_enabled}


class ServiceApply(BaseModel):
    model_config = ConfigDict(extra="forbid")
    version: int = Field(ge=1)
    expected_state: Literal["up", "down"]
    confirm: bool


async def service_state(name: str) -> str | None:
    try:
        async with asyncio.timeout(3):
            state, _, _ = parse_service(await actions.runner("sv", "status", name))
            return state
    except (OSError, TimeoutError, UnicodeError):
        return None


async def service_profile(name: str, user_id: int) -> tuple[int, dict[str, str]]:
    async with Session() as db:
        actor = await db.get(User, user_id)
        if not actor or not actor.is_active or actor.role not in {"admin", "operator"}:
            raise HTTPException(403, "Droits opérateur requis")
        row = await db.get(PowerProfile, name)
        if not row or not row.is_active:
            raise HTTPException(409, "Activer ce profil avant de gérer ses services")
        ServiceProvider(tuple(row.service_states))
        if not set(row.service_states).issubset(settings.managed_services):
            raise HTTPException(409, "Liste blanche modifiée ; éditer le profil")
        return row.version, dict(row.service_states)


@router.get("/{name}/services")
async def preview_services(name: Names, user: Operator) -> dict[str, object]:
    async with lock:
        version, targets = await service_profile(name, user.id)
        names = sorted(targets)
        states = await asyncio.gather(*(service_state(item) for item in names))
        return {
            "version": version,
            "enabled": settings.service_actions_enabled,
            "items": [
                {"name": item, "current": state, "desired": targets[item]}
                for item, state in zip(names, states, strict=True)
            ],
        }


@router.post("/{name}/services/{service}")
async def apply_service(
    name: Names, service: str, body: ServiceApply, user: Operator, request: Request
) -> dict[str, str]:
    if not body.confirm:
        raise HTTPException(422, "Confirmation explicite requise")
    if not settings.service_actions_enabled:
        raise HTTPException(403, "Actions services désactivées")
    async with lock:
        version, targets = await service_profile(name, user.id)
        if body.version != version or service not in targets:
            raise HTTPException(409, "Profil modifié ; refaire l'aperçu")
        if await service_state(service) != body.expected_state:
            raise HTTPException(409, "État modifié/inconnu ; refaire l'aperçu")
        if targets[service] == body.expected_state:
            return {"name": service, "status": "unchanged"}
        return await actions.execute(
            service,
            "start" if targets[service] == "up" else "stop",
            user.id,
            request.client.host if request.client else None,
            expected_state=body.expected_state,
        )
