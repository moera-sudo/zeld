# SPDX-License-Identifier: AGPL-3.0-or-later
"""bonuses

Revision ID: 0009
Revises: 0008
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0009"
down_revision: str | None = "0008"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "bonus",
        sa.Column("company_id", sa.Uuid(), nullable=False),
        sa.Column("employee_id", sa.Uuid(), nullable=False),
        sa.Column("amount", sa.Text(), nullable=False),
        sa.Column(
            "currency",
            sa.Enum(
                "USD",
                "KZT",
                name="bonus_currency",
                native_enum=False,
                create_constraint=True,
                length=32,
            ),
            nullable=False,
        ),
        sa.Column("reason", sa.Text(), nullable=True),
        sa.Column(
            "status",
            sa.Enum(
                "draft",
                "approved",
                "cancelled",
                name="bonus_status",
                native_enum=False,
                create_constraint=True,
                length=32,
            ),
            nullable=False,
        ),
        sa.Column("created_by_user_id", sa.Uuid(), nullable=False),
        sa.Column("approved_by_user_id", sa.Uuid(), nullable=True),
        sa.Column("approved_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("payout_id", sa.Uuid(), nullable=True),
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
        sa.ForeignKeyConstraint(
            ["company_id"], ["company.id"], name=op.f("fk_bonus_company_id_company")
        ),
        sa.ForeignKeyConstraint(
            ["employee_id"], ["employee.id"], name=op.f("fk_bonus_employee_id_employee")
        ),
        sa.ForeignKeyConstraint(
            ["created_by_user_id"], ["user.id"], name=op.f("fk_bonus_created_by_user_id_user")
        ),
        sa.ForeignKeyConstraint(
            ["approved_by_user_id"], ["user.id"], name=op.f("fk_bonus_approved_by_user_id_user")
        ),
        sa.ForeignKeyConstraint(
            ["payout_id"], ["payout.id"], name=op.f("fk_bonus_payout_id_payout")
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_bonus")),
    )
    op.create_index(op.f("ix_bonus_company_id"), "bonus", ["company_id"], unique=False)
    op.create_index(op.f("ix_bonus_employee_id"), "bonus", ["employee_id"], unique=False)


def downgrade() -> None:
    op.drop_index(op.f("ix_bonus_employee_id"), table_name="bonus")
    op.drop_index(op.f("ix_bonus_company_id"), table_name="bonus")
    op.drop_table("bonus")
