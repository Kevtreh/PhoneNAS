"""Hystérésis facultative, compatible avec les règles existantes."""

import sqlalchemy as sa
from alembic import op

revision = "0008"
down_revision = "0007"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "alert_rules", sa.Column("hysteresis", sa.Float(), nullable=False, server_default="0")
    )


def downgrade() -> None:
    raise RuntimeError("Restaurer une sauvegarde pré-migration ; aucun downgrade destructif")
