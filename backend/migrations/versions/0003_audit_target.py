"""Cible structurée pour les mutations des comptes."""

import sqlalchemy as sa
from alembic import op

revision = "0003"
down_revision = "0002"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("audit_log", sa.Column("target", sa.String(128), nullable=True))


def downgrade() -> None:
    raise RuntimeError("Restaurer la sauvegarde pré-migration")
