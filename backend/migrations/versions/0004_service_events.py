"""Événements runit et IP d'audit, migration additive."""

import sqlalchemy as sa
from alembic import op

revision = "0004"
down_revision = "0003"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("audit_log", sa.Column("ip", sa.String(64), nullable=True))
    op.create_table(
        "service_events",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("ts", sa.DateTime(timezone=True), nullable=False),
        sa.Column("name", sa.String(64), nullable=False),
        sa.Column("state", sa.String(16), nullable=False),
        sa.Column("previous_state", sa.String(16), nullable=True),
    )
    op.create_index("ix_service_events_ts", "service_events", ["ts"])
    op.create_index("ix_service_events_name", "service_events", ["name"])


def downgrade() -> None:
    raise RuntimeError("Restaurer la sauvegarde pré-migration")
