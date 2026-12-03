"""Consultation admin paginée : champs structurés uniquement, jamais de secret."""

from datetime import datetime
from typing import Annotated

from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel, ConfigDict
from sqlalchemy import select

from app.core.auth import require_admin
from app.core.database import Audit, Session, User

router = APIRouter(prefix="/api/v1/audit", tags=["audit"])


class AuditView(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    ts: datetime
    user_id: int | None
    ip: str | None
    action: str
    target: str | None
    status: str


@router.get("", response_model=list[AuditView])
async def entries(
    admin: Annotated[User, Depends(require_admin)],
    before: int | None = Query(None, gt=0),
    action: str | None = Query(None, max_length=64, pattern=r"^[a-zA-Z0-9_.-]+$"),
    status: str | None = Query(None, max_length=16, pattern=r"^[a-zA-Z0-9_.-]+$"),
) -> list[AuditView]:
    async with Session() as db:
        query = select(Audit).order_by(Audit.id.desc()).limit(100)
        if before is not None:
            query = query.where(Audit.id < before)
        if action is not None:
            query = query.where(Audit.action == action)
        if status is not None:
            query = query.where(Audit.status == status)
        rows = await db.scalars(query)
        return [AuditView.model_validate(row) for row in rows]
