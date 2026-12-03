"""Maintenance SQLite nommée, sans SQL ou chemin fourni par l'utilisateur."""

import asyncio

from app.core.database import Session


async def optimize() -> None:
    # PRAGMA via SQLAlchemy, littéral fixe nécessaire à la maintenance du moteur.
    # Pas de VACUUM bloquant/réécriture complète ni de changement de moteur.
    async with asyncio.timeout(15), Session() as db:
        connection = await db.connection()
        if connection.dialect.name != "sqlite":
            raise ValueError("Moteur non pris en charge")
        await connection.exec_driver_sql("PRAGMA optimize")
        await db.commit()
