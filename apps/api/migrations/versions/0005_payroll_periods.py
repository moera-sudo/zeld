# SPDX-License-Identifier: AGPL-3.0-or-later
"""payroll periods and locked quote snapshots

Revision ID: 0005
Revises: 0004
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0005"
down_revision: str | None = "0004"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "payroll_period",
        sa.Column("company_id", sa.Uuid(), nullable=False),
        sa.Column("period_start", sa.Date(), nullable=False),
        sa.Column("period_end", sa.Date(), nullable=False),
        sa.Column(
            "status",
            sa.Enum(
                "draft",
                "approved",
                "processing",
                "completed",
                "partial",
                name="payroll_period_status",
                native_enum=False,
                create_constraint=True,
                length=32,
            ),
            nullable=False,
        ),
        sa.Column("approved_by_user_id", sa.Uuid(), nullable=True),
        sa.Column("approved_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("processing_started_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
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
            "period_end >= period_start", name=op.f("ck_payroll_period_period_dates")
        ),
        sa.ForeignKeyConstraint(
            ["approved_by_user_id"],
            ["user.id"],
            name=op.f("fk_payroll_period_approved_by_user_id_user"),
        ),
        sa.ForeignKeyConstraint(
            ["company_id"], ["company.id"], name=op.f("fk_payroll_period_company_id_company")
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_payroll_period")),
        sa.UniqueConstraint(
            "company_id",
            "period_start",
            "period_end",
            name=op.f("uq_payroll_period_company_id_period_start_period_end"),
        ),
    )
    op.create_index(op.f("ix_payroll_period_company_id"), "payroll_period", ["company_id"])

    op.create_table(
        "payroll_period_rate",
        sa.Column("period_id", sa.Uuid(), nullable=False),
        sa.Column(
            "currency",
            sa.Enum(
                "USD",
                "KZT",
                name="period_rate_currency",
                native_enum=False,
                create_constraint=True,
                length=32,
            ),
            nullable=False,
        ),
        sa.Column("fiat_per_zec", sa.Numeric(precision=24, scale=12), nullable=False),
        sa.Column("observed_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("source", sa.String(length=128), nullable=False),
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.ForeignKeyConstraint(
            ["period_id"],
            ["payroll_period.id"],
            ondelete="CASCADE",
            name=op.f("fk_payroll_period_rate_period_id_payroll_period"),
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_payroll_period_rate")),
        sa.UniqueConstraint(
            "period_id", "currency", name=op.f("uq_payroll_period_rate_period_id_currency")
        ),
    )
    op.create_index(op.f("ix_payroll_period_rate_period_id"), "payroll_period_rate", ["period_id"])

    op.add_column("payout", sa.Column("period_id", sa.Uuid(), nullable=True))
    op.add_column(
        "payout", sa.Column("rate_observed_at", sa.DateTime(timezone=True), nullable=True)
    )
    op.add_column("payout", sa.Column("rate_source", sa.String(length=128), nullable=True))
    op.add_column("payout", sa.Column("network_fee_zat", sa.Text(), nullable=True))
    op.execute("UPDATE payout SET rate_source = 'legacy' WHERE rate_source IS NULL")
    op.alter_column("payout", "rate_source", nullable=False)
    op.create_foreign_key(
        op.f("fk_payout_period_id_payroll_period"),
        "payout",
        "payroll_period",
        ["period_id"],
        ["id"],
        ondelete="SET NULL",
    )
    op.create_index(op.f("ix_payout_period_id"), "payout", ["period_id"])


def downgrade() -> None:
    op.drop_index(op.f("ix_payout_period_id"), table_name="payout")
    op.drop_constraint(op.f("fk_payout_period_id_payroll_period"), "payout", type_="foreignkey")
    op.drop_column("payout", "network_fee_zat")
    op.drop_column("payout", "rate_source")
    op.drop_column("payout", "rate_observed_at")
    op.drop_column("payout", "period_id")
    op.drop_index(op.f("ix_payroll_period_rate_period_id"), table_name="payroll_period_rate")
    op.drop_table("payroll_period_rate")
    op.drop_index(op.f("ix_payroll_period_company_id"), table_name="payroll_period")
    op.drop_table("payroll_period")
