"""Planificateur intégré, cron UTC, aucun shell ni paramètre exécutable libre."""

import asyncio
import logging
from datetime import UTC, datetime, timedelta
from typing import Annotated, Literal

from apscheduler.triggers.cron import CronTrigger  # type: ignore[import-untyped]
from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, ConfigDict, Field, field_validator
from sqlalchemy import func, select, update
from sqlalchemy.exc import IntegrityError

from app import auto_repair, automations
from app.core.auth import CurrentUser, require_admin
from app.core.config import settings
from app.core.database import Audit, ScheduledTask, Session, TaskRun, User
from app.database_maintenance import optimize
from app.managed_logs import rotate as rotate_logs
from app.metric_store import write_samples
from app.power import heavy_allowed, mutate
from app.service_actions import operator

router = APIRouter(prefix="/api/v1/maintenance/tasks", tags=["maintenance"])
Admin = Annotated[User, Depends(require_admin)]
Operator = Annotated[User, Depends(operator)]
lock = asyncio.Lock()
scheduler_status = "disabled"
Actions = Literal[
    "metrics.purge",
    "database.optimize",
    "logs.rotate",
    "power.performance",
    "power.balanced",
    "power.eco",
]


def next_time(cron: str, now: datetime) -> datetime:
    result: object = CronTrigger.from_crontab(cron, timezone=UTC).get_next_fire_time(
        None, now + timedelta(microseconds=1)
    )
    if not isinstance(result, datetime):
        raise ValueError("Cron sans prochaine occurrence")
    return result


class TaskBody(BaseModel):
    model_config = ConfigDict(extra="forbid")
    name: str = Field(min_length=1, max_length=64, pattern=r"^[a-zA-Z0-9_. -]+$")
    action: Actions
    cron: str = Field(default="0 * * * *", min_length=9, max_length=100)
    enabled: bool = False

    @field_validator("cron")
    @classmethod
    def valid_cron(cls, value: str) -> str:
        next_time(value, datetime.now(UTC))
        return value


class TaskView(TaskBody):
    model_config = ConfigDict(extra="forbid", from_attributes=True)
    id: int
    next_run: datetime


class RunView(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    task_id: int
    started_at: datetime
    finished_at: datetime | None
    status: str


async def save_task(body: TaskBody, actor: User, ip: str | None, task_id: int | None) -> TaskView:
    async with lock, Session() as db:
        current = await db.get(User, actor.id)
        if not current or not current.is_active or current.role != "admin":
            raise HTTPException(403, "Droits administrateur requis")
        row = await db.get(ScheduledTask, task_id) if task_id is not None else None
        if task_id is not None and row is None:
            raise HTTPException(404, "Tâche absente")
        if row is None:
            count = await db.scalar(select(func.count()).select_from(ScheduledTask))
            if count is not None and count >= 32:
                raise HTTPException(409, "Maximum 32 tâches")
            row = ScheduledTask(owner_id=actor.id)
            db.add(row)
        row.name, row.action, row.cron = body.name, body.action, body.cron
        row.enabled = body.enabled
        row.next_run = next_time(body.cron, datetime.now(UTC))
        try:
            await db.flush()
            db.add(
                Audit(
                    user_id=actor.id,
                    action="tasks.save",
                    target=f"task:{row.id}",
                    status="ok",
                    ip=ip,
                )
            )
            await db.commit()
        except IntegrityError:
            await db.rollback()
            raise HTTPException(409, "Nom déjà utilisé") from None
        return TaskView.model_validate(row)


async def finish(run_id: int, task_id: int, actor_id: int, status: str, ip: str | None) -> None:
    async with Session() as db:
        await db.execute(
            update(TaskRun)
            .where(TaskRun.id == run_id)
            .values(status=status, finished_at=datetime.now(UTC))
        )
        db.add(
            Audit(
                user_id=actor_id, action="tasks.run", target=f"task:{task_id}", status=status, ip=ip
            )
        )
        await db.commit()


async def run_task(task_id: int, actor_id: int | None, ip: str | None = None) -> RunView:
    if not settings.maintenance_jobs_enabled:
        raise HTTPException(403, "Exécution des tâches désactivée")
    if lock.locked():
        raise HTTPException(409, "Une tâche ou modification est déjà en cours")
    async with lock:
        now = datetime.now(UTC)
        async with Session() as db:
            task = await db.get(ScheduledTask, task_id)
            if not task or not task.enabled:
                raise HTTPException(404, "Tâche absente ou désactivée")
            owner = await db.get(User, task.owner_id)
            actor = await db.get(User, actor_id if actor_id is not None else task.owner_id)
            if (
                not owner
                or not owner.is_active
                or owner.role != "admin"
                or not actor
                or not actor.is_active
                or actor.role not in {"admin", "operator"}
            ):
                raise HTTPException(403, "Compte propriétaire ou acteur non autorisé")
            # Une édition peut reporter une tâche entre le SELECT de tick et le claim.
            if actor_id is None and task.next_run.replace(tzinfo=UTC) > now:
                raise HTTPException(409, "Occurrence reportée depuis la sélection")
            if (
                task.action in {"metrics.purge", "database.optimize", "logs.rotate"}
                and not heavy_allowed()
            ):
                raise HTTPException(423, "Maintenance lourde suspendue")
            previous = await db.scalar(
                select(TaskRun)
                .where(TaskRun.task_id == task.id)
                .order_by(TaskRun.id.desc())
                .limit(1)
            )
            if previous and (now - previous.started_at.replace(tzinfo=UTC)).total_seconds() < 60:
                raise HTTPException(429, "Une exécution par tâche et par minute maximum")
            task.next_run = next_time(task.cron, now)
            run = TaskRun(task_id=task.id, started_at=now, status="requested")
            db.add(run)
            db.add(
                Audit(
                    user_id=actor.id,
                    action="tasks.run",
                    target=f"task:{task.id}",
                    status="requested",
                    ip=ip,
                )
            )
            await db.commit()
            action, run_id, executor_id = task.action, run.id, actor.id
        status = "ok"
        try:
            if action == "metrics.purge":
                async with Session() as db:
                    await write_samples(db, [], now)
                    await db.commit()
            elif action == "logs.rotate":
                rotate_logs()
            elif action == "database.optimize":
                await optimize()
            elif action in {"power.performance", "power.balanced", "power.eco"}:
                await mutate(action.split(".")[1], executor_id, ip)
            else:
                raise ValueError("Action non autorisée")
        except asyncio.CancelledError:
            await asyncio.shield(finish(run_id, task_id, executor_id, "cancelled", ip))
            raise
        except Exception:
            # Pas de détail d'exception, de secret ou de SQL dans l'API/historique.
            status = "failed"
        await finish(run_id, task_id, executor_id, status, ip)
        async with Session() as db:
            record = await db.get(TaskRun, run_id)
            assert record is not None
            return RunView.model_validate(record)


async def tick() -> None:
    if not settings.maintenance_jobs_enabled:
        return
    async with Session() as db:
        due = list(
            await db.scalars(
                select(ScheduledTask.id)
                .where(ScheduledTask.enabled.is_(True), ScheduledTask.next_run <= datetime.now(UTC))
                .order_by(ScheduledTask.next_run)
                .limit(4)
            )
        )
    for task_id in due:
        try:
            await run_task(task_id, None)
        except HTTPException:
            continue


async def loop() -> None:
    global scheduler_status
    while True:
        try:
            await tick()
            await auto_repair.tick()
            await automations.tick()
            from app.nas import purge_trash

            await purge_trash()
            from app.nas_backups import tick as backup_tick

            await backup_tick()
            scheduler_status = (
                "ok"
                if (
                    settings.maintenance_jobs_enabled
                    or settings.auto_repair_enabled
                    or settings.automations_enabled
                )
                else "disabled"
            )
        except Exception:
            if scheduler_status != "unavailable":
                logging.getLogger(__name__).warning("scheduler_unavailable")
            scheduler_status = "unavailable"
        await asyncio.sleep(15)


@router.get("", response_model=list[TaskView])
async def tasks(user: CurrentUser) -> list[TaskView]:
    async with Session() as db:
        rows = await db.scalars(select(ScheduledTask).order_by(ScheduledTask.id).limit(32))
        return [TaskView.model_validate(row) for row in rows]


@router.post("", response_model=TaskView, status_code=201)
async def create(body: TaskBody, user: Admin, request: Request) -> TaskView:
    return await save_task(body, user, request.client.host if request.client else None, None)


@router.put("/{task_id}", response_model=TaskView)
async def edit(task_id: int, body: TaskBody, user: Admin, request: Request) -> TaskView:
    return await save_task(body, user, request.client.host if request.client else None, task_id)


@router.post("/{task_id}/run", response_model=RunView)
async def manual(task_id: int, user: Operator, request: Request) -> RunView:
    return await run_task(task_id, user.id, request.client.host if request.client else None)


@router.get("/runs/history", response_model=list[RunView])
async def runs(user: CurrentUser) -> list[RunView]:
    async with Session() as db:
        rows = await db.scalars(select(TaskRun).order_by(TaskRun.id.desc()).limit(100))
        return [RunView.model_validate(row) for row in rows]


@router.get("/status")
async def status(user: CurrentUser) -> dict[str, object]:
    return {"enabled": settings.maintenance_jobs_enabled, "status": scheduler_status}
