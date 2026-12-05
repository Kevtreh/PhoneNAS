"""Mode maintenance durable, désactivé ; aucune sauvegarde ni opération externe."""

import sqlalchemy as sa
from alembic import op

revision = "0011"
down_revision = "0010"
branch_labels = None
depends_on = None


def upgrade() -> None:
    table = op.create_table(
        "maintenance_state",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("enabled", sa.Boolean, nullable=False),
        sa.Column("version", sa.Integer, nullable=False),
        sa.Column("backup_status", sa.String(16), nullable=False),
        sa.Column("backup_at", sa.DateTime(timezone=True)),
        sa.Column("backup_bytes", sa.Integer),
        sa.Column("backup_name", sa.String(96)),
        sa.Column("backup_sha256", sa.String(64)),
    )
    op.bulk_insert(table, [{"id": 1, "enabled": False, "version": 0, "backup_status": "none"}])


def downgrade() -> None:
    raise RuntimeError("Restaurer la sauvegarde pré-migration")
