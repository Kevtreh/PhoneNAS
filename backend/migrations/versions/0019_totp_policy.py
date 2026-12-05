"""Politique MFA session et anti-rejeu TOTP, aucun secret en DB/API."""

import sqlalchemy as sa
from alembic import op

revision = "0019"
down_revision = "0018"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "users", sa.Column("totp_counter", sa.Integer, nullable=False, server_default="-1")
    )
    op.add_column(
        "sessions", sa.Column("mfa_policy", sa.String(64), nullable=False, server_default="")
    )


def downgrade() -> None:
    raise RuntimeError("Restaurer la copie privée pré-migration ; pas d'effacement anti-rejeu")
