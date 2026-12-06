"""Choix produit : tous administrateurs et persistance du cookie par session."""

import sqlalchemy as sa
from alembic import op

revision = "0020"
down_revision = "0019"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "sessions", sa.Column("remember_me", sa.Boolean, nullable=False, server_default="0")
    )
    # Changement de droits explicite : aucun ancien jeton ne survit à cette conversion.
    op.execute(sa.text("UPDATE sessions SET revoked = 1"))
    op.execute(sa.text("UPDATE users SET role = 'admin'"))


def downgrade() -> None:
    raise RuntimeError("Restauration de la sauvegarde privée pré-migration requise")
