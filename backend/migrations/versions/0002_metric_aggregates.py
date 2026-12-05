"""Métriques normalisées et agrégats, migration additive sans suppression historique."""

import sqlalchemy as sa
from alembic import op

revision = "0002"
down_revision = "0001"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "metric_samples",
        sa.Column("ts", sa.DateTime(timezone=True), primary_key=True),
        sa.Column("metric_key", sa.String(192), primary_key=True),
        sa.Column("value", sa.Float, nullable=False),
    )
    for table in ("metric_1m", "metric_1h", "metric_1d"):
        op.create_table(
            table,
            sa.Column("ts", sa.DateTime(timezone=True), primary_key=True),
            sa.Column("metric_key", sa.String(192), primary_key=True),
            sa.Column("avg", sa.Float, nullable=False),
            sa.Column("minimum", sa.Float, nullable=False),
            sa.Column("maximum", sa.Float, nullable=False),
            sa.Column("count", sa.Integer, nullable=False),
        )


def downgrade() -> None:
    raise RuntimeError("Restaurer la sauvegarde pré-migration ; downgrade destructif interdit")
