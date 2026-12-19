# SPDX-License-Identifier: AGPL-3.0-or-later
"""payouts can be cancelled, employees can be dismissed into the archive

Revision ID: 0011
Revises: 0010
"""

from collections.abc import Sequence

from alembic import op

revision: str = "0011"
down_revision: str | None = "0010"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

PAYOUT_STATUSES = ("pending", "sending", "unknown", "sent", "confirmed", "failed")
EMPLOYEE_STATUSES = ("invited", "pending_verification", "active", "paused")


def _replace_check(table: str, values: tuple[str, ...]) -> None:
    listed = ", ".join(f"'{value}'" for value in values)
    op.drop_constraint(op.f(f"ck_{table}_status"), table, type_="check")
    op.create_check_constraint(op.f(f"ck_{table}_status"), table, f"status IN ({listed})")


def upgrade() -> None:
    _replace_check("payout", (*PAYOUT_STATUSES, "cancelled"))
    _replace_check("employee", (*EMPLOYEE_STATUSES, "dismissed"))


def downgrade() -> None:
    # **Important: rows with the new values must be changed first, the old checks reject them
    op.execute("UPDATE payout SET status = 'failed' WHERE status = 'cancelled'")
    op.execute("UPDATE employee SET status = 'paused' WHERE status = 'dismissed'")
    _replace_check("payout", PAYOUT_STATUSES)
    _replace_check("employee", EMPLOYEE_STATUSES)
