# SPDX-License-Identifier: AGPL-3.0-or-later
"""salary settings

Revision ID: 0002
Revises: 0001
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0002"
down_revision: str | None = "0001"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "salary_setting",
        sa.Column("employee_id", sa.Uuid(), nullable=False),
        # Salary data is Fernet-encrypted by EncryptedDecimal in the application.
        sa.Column("amount", sa.Text(), nullable=False),
        sa.Column(
            "currency",
            sa.Enum(
                "USD",
                "KZT",
                name="salary_currency",
                native_enum=False,
                create_constraint=True,
                length=32,
            ),
            nullable=False,
        ),
        sa.Column("priority", sa.Integer(), nullable=False),
        sa.Column("payout_date", sa.Date(), nullable=False),
        sa.Column("payout_time", sa.Time(timezone=False), nullable=False),
        sa.Column("timezone", sa.String(length=64), nullable=False),
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.CheckConstraint(
            "priority >= 1 AND priority <= 1000", name=op.f("ck_salary_setting_priority_range")
        ),
        sa.ForeignKeyConstraint(
            ["employee_id"],
            ["employee.id"],
            ondelete="CASCADE",
            name=op.f("fk_salary_setting_employee_id_employee"),
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_salary_setting")),
        sa.UniqueConstraint("employee_id", name=op.f("uq_salary_setting_employee_id")),
    )


def downgrade() -> None:
    op.drop_table("salary_setting")
