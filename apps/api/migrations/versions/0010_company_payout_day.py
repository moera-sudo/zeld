# SPDX-License-Identifier: AGPL-3.0-or-later
"""payouts start on the company payout day, salary settings lose their own window

Revision ID: 0010
Revises: 0009
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0010"
down_revision: str | None = "0009"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.drop_column("salary_setting", "payout_date")
    op.drop_column("salary_setting", "payout_time")
    op.drop_column("salary_setting", "timezone")


def downgrade() -> None:
    # The old window is lost, the defaults only make the columns valid again
    op.add_column(
        "salary_setting",
        sa.Column("timezone", sa.String(length=64), nullable=False, server_default="UTC"),
    )
    op.add_column(
        "salary_setting",
        sa.Column("payout_time", sa.Time(timezone=False), nullable=False, server_default="09:00"),
    )
    op.add_column(
        "salary_setting",
        sa.Column("payout_date", sa.Date(), nullable=False, server_default=sa.func.current_date()),
    )
