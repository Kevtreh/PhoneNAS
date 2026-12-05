"""Rapports durables de sauvegarde/restauration, sans nouveau daemon."""

import sqlalchemy as sa
from alembic import op

revision = "0017"
down_revision = "0016"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "nas_backup_runs",
        sa.Column("id", sa.String(48), primary_key=True),
        sa.Column("profile", sa.String(32), nullable=False),
        sa.Column("owner_id", sa.Integer, sa.ForeignKey("users.id"), nullable=False),
        sa.Column("operation", sa.String(16), nullable=False),
        sa.Column("status", sa.String(32), nullable=False),
        sa.Column("started_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("finished_at", sa.DateTime(timezone=True)),
        sa.Column("due_key", sa.String(80), unique=True),
        sa.Column("bytes", sa.Integer, nullable=False),
    )
    op.create_index("ix_nas_backup_runs_owner_id", "nas_backup_runs", ["owner_id"])


def downgrade() -> None:
    raise RuntimeError("Restaurer la copie privée pré-migration")
