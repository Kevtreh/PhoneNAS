"""Politiques d'auto-réparation désactivées par défaut ; aucune commande."""

import sqlalchemy as sa
from alembic import op

revision = "0010"
down_revision = "0009"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "repair_policies",
        sa.Column("service", sa.String(64), primary_key=True),
        sa.Column("owner_id", sa.Integer, sa.ForeignKey("users.id"), nullable=False),
        sa.Column("enabled", sa.Boolean, nullable=False),
        sa.Column("down_duration_s", sa.Integer, nullable=False),
        sa.Column("version", sa.Integer, nullable=False),
        sa.Column("activated_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("pending_since", sa.DateTime(timezone=True)),
        sa.Column("last_sample_at", sa.DateTime(timezone=True)),
        sa.Column("last_attempt_at", sa.DateTime(timezone=True)),
        sa.Column("observed_state", sa.String(16), nullable=False),
        sa.Column("last_result", sa.String(32)),
    )


def downgrade() -> None:
    raise RuntimeError("Restaurer la sauvegarde pré-migration")
