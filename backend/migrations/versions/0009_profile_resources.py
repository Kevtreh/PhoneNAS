"""Concurrence des providers et états souhaités, aucun effet sur les services."""

import sqlalchemy as sa
from alembic import op

revision = "0009"
down_revision = "0008"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "power_profiles", sa.Column("workers", sa.Integer(), nullable=False, server_default="4")
    )
    op.add_column(
        "power_profiles",
        sa.Column("service_states", sa.JSON(), nullable=False, server_default="{}"),
    )
    op.add_column(
        "power_profiles", sa.Column("version", sa.Integer(), nullable=False, server_default="1")
    )
    table = sa.table(
        "power_profiles", sa.column("name", sa.String()), sa.column("workers", sa.Integer())
    )
    op.execute(table.update().where(table.c.name == "performance").values(workers=8))
    op.execute(table.update().where(table.c.name == "eco").values(workers=1))


def downgrade() -> None:
    raise RuntimeError("Restaurer la sauvegarde pré-migration")
