"""Corbeille NAS privée ; aucune racine activée."""

import sqlalchemy as sa
from alembic import op

revision = "0014"
down_revision = "0013"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "nas_trash",
        sa.Column("id", sa.String(64), primary_key=True),
        sa.Column("owner_id", sa.Integer, sa.ForeignKey("users.id"), nullable=False),
        sa.Column("root", sa.String(32), nullable=False),
        sa.Column("original_path", sa.String(1024), nullable=False),
        sa.Column("status", sa.String(32), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_nas_trash_owner_id", "nas_trash", ["owner_id"])


def downgrade() -> None:
    raise RuntimeError("Restaurer la copie privée pré-migration")
