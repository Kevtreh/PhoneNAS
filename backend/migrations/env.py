"""Migrations async, URL lue exclusivement depuis les settings."""

import asyncio

from alembic import context
from sqlalchemy.engine import Connection

from app.core.database import Base, engine


def run(connection: Connection) -> None:
    context.configure(connection=connection, target_metadata=Base.metadata)
    with context.begin_transaction():
        context.run_migrations()


async def migrate() -> None:
    async with engine.connect() as connection:
        await connection.run_sync(run)
    await engine.dispose()


asyncio.run(migrate())
