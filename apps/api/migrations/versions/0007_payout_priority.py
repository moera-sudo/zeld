# SPDX-License-Identifier: AGPL-3.0-or-later
"""freeze payout priority for approved payroll runs

Revision ID: 0007
Revises: 0006
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0007"
down_revision: str | None = "0006"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column(
        "payout",
        sa.Column("priority", sa.Integer(), server_default="1000", nullable=False),
    )


def downgrade() -> None:
    op.drop_column("payout", "priority")
