"""Création initiale locale uniquement : python -m app.bootstrap (saisie masquée)."""

import asyncio
import getpass

from sqlalchemy import select

from app.core.auth import Credentials, hasher
from app.core.database import Audit, Session, User


async def create_admin(username: str, password: str) -> None:
    Credentials(username=username, password=password)
    if len(password) < 12:
        raise ValueError("Mot de passe : au moins 12 caractères")
    async with Session() as db:
        if await db.scalar(select(User.id).limit(1)) is not None:
            raise ValueError("Initialisation déjà effectuée")
        db.add(
            User(
                username=username,
                password_hash=await asyncio.to_thread(hasher.hash, password),
                role="admin",
                is_active=True,
            )
        )
        db.add(Audit(action="bootstrap", status="ok"))
        await db.commit()


if __name__ == "__main__":
    asyncio.run(create_admin(input("Compte administrateur : "), getpass.getpass("Mot de passe : ")))
