"""Commandes nommées uniquement : aucune chaîne shell, audit avant effet externe."""

import asyncio
import time
from collections import defaultdict, deque
from collections.abc import Callable
from datetime import UTC, datetime, timedelta
from typing import Annotated, Literal

from fastapi import APIRouter, Depends, HTTPException, Path, Request
from pydantic import BaseModel, ConfigDict
from sqlalchemy import func, select

from app.core.auth import CurrentUser
from app.core.config import settings
from app.core.database import Audit, MaintenanceState, PowerProfile, RepairPolicy, Session, User
from app.providers.android import CommandRunner, ServiceProvider, parse_service, run_command

router = APIRouter(prefix="/api/v1/services", tags=["service-actions"])
COMMANDS = {"start": "up", "stop": "down", "restart": "restart"}


def operator(user: CurrentUser) -> User:
    if user.role not in ("admin", "operator"):
        raise HTTPException(403, "Rôle opérateur requis")
    return user


class ActionBody(BaseModel):
    model_config = ConfigDict(extra="forbid")
    action: Literal["start", "stop", "restart"]


class ServiceActions:
    def __init__(
        self, runner: CommandRunner = run_command, clock: Callable[[], float] = time.monotonic
    ) -> None:
        self.runner = runner
        self.clock = clock
        self.attempts: dict[str, deque[float]] = defaultdict(deque)
        self.locks: dict[str, asyncio.Lock] = {}

    async def execute(
        self,
        name: str,
        action: str,
        actor_id: int,
        ip: str | None,
        expected_state: Literal["up", "down"] | None = None,
        admin_only: bool = False,
        automatic: bool = False,
        repair_version: int | None = None,
    ) -> dict[str, str]:
        # Contrôle également dans le moteur : pas seulement à la frontière HTTP.
        if action not in COMMANDS:
            raise HTTPException(422, "Action non autorisée")
        if not settings.service_actions_enabled or name not in settings.managed_services:
            raise HTTPException(403, "Gestion de ce service non autorisée")
        ServiceProvider(
            settings.managed_services
        )  # validation des noms configurés, pas d'exécution
        if len(self.locks) >= 8 and name not in self.locks:
            raise HTTPException(503, "Configuration modifiée : redémarrage applicatif requis")
        lock = self.locks.setdefault(name, asyncio.Lock())
        # Refus plutôt qu'une file d'attente illimitée de mutations.
        if lock.locked():
            raise HTTPException(409, "Action déjà en cours")
        async with lock:
            if expected_state is not None:
                try:
                    async with asyncio.timeout(3):
                        current, _, _ = parse_service(await self.runner("sv", "status", name))
                except (OSError, TimeoutError, UnicodeError):
                    raise HTTPException(409, "État indisponible ; refaire l'aperçu") from None
                if current != expected_state:
                    raise HTTPException(409, "État modifié ; refaire l'aperçu")
            now = self.clock()
            attempts = self.attempts[name]
            while attempts and now - attempts[0] >= 600:
                attempts.popleft()
            if len(attempts) >= 3:
                raise HTTPException(
                    429,
                    "Maximum 3 tentatives par service en 10 minutes",
                    headers={"Retry-After": str(max(1, int(600 - (now - attempts[0]))))},
                )
            async with Session() as db:
                actor = await db.get(User, actor_id)
                if (
                    not actor
                    or not actor.is_active
                    or actor.role not in ("operator", "admin")
                    or (admin_only and actor.role != "admin")
                ):
                    raise HTTPException(403, "Droits opérateur requis")
                maintenance = await db.get(MaintenanceState, 1)
                if maintenance and maintenance.enabled:
                    if repair_version is not None or automatic:
                        raise HTTPException(423, "Auto-réparation suspendue en maintenance")
                    if action == "restart":
                        age = (
                            (
                                datetime.now(UTC) - maintenance.backup_at.replace(tzinfo=UTC)
                            ).total_seconds()
                            if maintenance.backup_at
                            else float("inf")
                        )
                        from app.sqlite_backup import available

                        if (
                            maintenance.backup_status != "ready"
                            or not 0 <= age <= 900
                            or not available(
                                settings.maintenance_backup_directory,
                                maintenance.backup_name,
                                maintenance.backup_bytes,
                            )
                        ):
                            raise HTTPException(423, "Sauvegarde récente requise avant redémarrage")
                if automatic:
                    profiles = list(
                        await db.scalars(
                            select(PowerProfile).where(PowerProfile.is_active.is_(True)).limit(2)
                        )
                    )
                    if len(profiles) > 1 or any(
                        profile.service_states.get(name) == "down" for profile in profiles
                    ):
                        raise HTTPException(409, "Arrêt intentionnel par profil")
                if repair_version is not None:
                    repair = await db.get(RepairPolicy, name)
                    profiles = list(
                        await db.scalars(
                            select(PowerProfile).where(PowerProfile.is_active.is_(True)).limit(2)
                        )
                    )
                    if (
                        not settings.auto_repair_enabled
                        or not repair
                        or not repair.enabled
                        or repair.version != repair_version
                        or repair.owner_id != actor_id
                        or actor.role != "admin"
                        or name not in settings.supervised_services
                    ):
                        raise HTTPException(403, "Politique de réparation révoquée")
                    if len(profiles) > 1 or any(
                        profile.service_states.get(name) == "down" for profile in profiles
                    ):
                        raise HTTPException(409, "Service arrêté intentionnellement par le profil")
                # Budget également durable : un redémarrage de l'API ne le remet pas à zéro.
                count = await db.scalar(
                    select(func.count())
                    .select_from(Audit)
                    .where(
                        Audit.target == f"service:{name}",
                        Audit.status == "requested",
                        Audit.action.in_(["services.start", "services.stop", "services.restart"]),
                        Audit.ts >= datetime.now(UTC) - timedelta(seconds=600),
                    )
                )
                if count is not None and count >= 3:
                    raise HTTPException(
                        429,
                        "Budget de mutations épuisé pour ce service",
                        headers={"Retry-After": "600"},
                    )
                # Échec de l'audit préalable => aucune commande ne part.
                db.add(
                    Audit(
                        user_id=actor_id,
                        action=f"services.{action}",
                        target=f"service:{name}",
                        status="requested",
                        ip=ip,
                    )
                )
                await db.commit()
            attempts.append(now)
            status = "failed"
            try:
                async with asyncio.timeout(5):
                    output = await self.runner("sv", "-w", "1", COMMANDS[action], name)
                    if output is not None:
                        state, _, _ = parse_service(await self.runner("sv", "status", name))
                        expected = "down" if action == "stop" else "up"
                        if state == expected:
                            status = "ok"
            except (OSError, TimeoutError, UnicodeError):
                status = "failed"
            except asyncio.CancelledError:
                # L'intention est déjà durable ; le runner tue/récolte son processus.
                await asyncio.shield(self.record(actor_id, name, action, "cancelled", ip))
                raise
            await self.record(actor_id, name, action, status, ip)
            if status != "ok":
                raise HTTPException(
                    502, "État attendu non confirmé ; consulter le service avant de réessayer"
                )
            return {"name": name, "action": action, "status": status}

    async def record(
        self, user_id: int, name: str, action: str, status: str, ip: str | None
    ) -> None:
        async with Session() as db:
            db.add(
                Audit(
                    user_id=user_id,
                    action=f"services.{action}",
                    target=f"service:{name}",
                    status=status,
                    ip=ip,
                )
            )
            await db.commit()


actions = ServiceActions()


@router.post("/{name}/actions")
async def service_action(
    name: Annotated[str, Path(pattern=r"^[A-Za-z0-9][A-Za-z0-9-]{0,63}$")],
    body: ActionBody,
    user: Annotated[User, Depends(operator)],
    request: Request,
) -> dict[str, str]:
    return await actions.execute(
        name, body.action, user.id, request.client.host if request.client else None
    )
