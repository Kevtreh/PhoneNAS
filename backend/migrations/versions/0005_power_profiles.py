"""Profils applicatifs, aucun effet sur Android ou le réseau."""

import sqlalchemy as sa
from alembic import op

revision = "0005"
down_revision = "0004"
branch_labels = None
depends_on = None


def upgrade() -> None:
    table = op.create_table(
        "power_profiles",
        sa.Column("name", sa.String(32), primary_key=True),
        sa.Column("interval_s", sa.Integer, nullable=False),
        sa.Column("pause_heavy", sa.Boolean, nullable=False),
        sa.Column("thermal_limit_c", sa.Float, nullable=False),
        sa.Column("is_active", sa.Boolean, nullable=False),
    )
    op.bulk_insert(
        table,
        [
            {
                "name": "performance",
                "interval_s": 5,
                "pause_heavy": False,
                "thermal_limit_c": 60,
                "is_active": False,
            },
            {
                "name": "balanced",
                "interval_s": 10,
                "pause_heavy": False,
                "thermal_limit_c": 60,
                "is_active": True,
            },
            {
                "name": "eco",
                "interval_s": 30,
                "pause_heavy": True,
                "thermal_limit_c": 55,
                "is_active": False,
            },
        ],
    )


def downgrade() -> None:
    raise RuntimeError("Restaurer la sauvegarde pré-migration")
