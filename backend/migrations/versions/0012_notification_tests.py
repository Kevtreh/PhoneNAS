"""Outbox de tests explicites, séparée des incidents ; aucun envoi."""

import sqlalchemy as sa
from alembic import op

revision = "0012"
down_revision = "0011"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "notification_tests",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("owner_id", sa.Integer, sa.ForeignKey("users.id"), nullable=False),
        sa.Column("channel", sa.String(16), nullable=False),
        sa.Column("status", sa.String(16), nullable=False),
        sa.Column("requested_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("attempted_at", sa.DateTime(timezone=True)),
        sa.Column("completed_at", sa.DateTime(timezone=True)),
        sa.Column("result_code", sa.String(32)),
    )
    op.create_index("ix_notification_tests_owner_id", "notification_tests", ["owner_id"])
    op.create_index("ix_notification_tests_status", "notification_tests", ["status"])
    op.create_index("ix_notification_tests_requested_at", "notification_tests", ["requested_at"])


def downgrade() -> None:
    raise RuntimeError("Restaurer la sauvegarde pré-migration")
