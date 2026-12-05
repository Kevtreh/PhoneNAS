"""Identité corbeille ; legacy vide non adopté ni purgé automatiquement."""

import sqlalchemy as sa
from alembic import op

revision = "0018"
down_revision = "0017"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "nas_trash", sa.Column("fingerprint", sa.String(64), nullable=False, server_default="")
    )


def downgrade() -> None:
    raise RuntimeError("Restaurer la copie privée pré-migration")
