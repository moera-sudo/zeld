# SPDX-License-Identifier: AGPL-3.0-or-later
"""signing keys, income certificates, ZNS bindings, payout address frozen at approval

Revision ID: 0008
Revises: 0007
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0008"
down_revision: str | None = "0007"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def _timestamps() -> list[sa.Column]:
    return [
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
    ]


def upgrade() -> None:
    op.add_column(
        "payout",
        sa.Column("address_from_approval", sa.Boolean(), server_default="false", nullable=False),
    )

    op.create_table(
        "company_signing_key",
        sa.Column("company_id", sa.Uuid(), nullable=False),
        sa.Column("key_id", sa.String(length=32), nullable=False),
        sa.Column("public_key", sa.String(length=64), nullable=False),
        sa.Column("private_key", sa.Text(), nullable=False),
        sa.Column("retired_at", sa.DateTime(timezone=True), nullable=True),
        *_timestamps(),
        sa.ForeignKeyConstraint(
            ["company_id"], ["company.id"], name=op.f("fk_company_signing_key_company_id_company")
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_company_signing_key")),
        sa.UniqueConstraint("key_id", name=op.f("uq_company_signing_key_key_id")),
    )
    op.create_index(
        op.f("ix_company_signing_key_company_id"),
        "company_signing_key",
        ["company_id"],
        unique=False,
    )
    op.create_index(
        "uq_company_signing_key_active",
        "company_signing_key",
        ["company_id"],
        unique=True,
        postgresql_where=sa.text("retired_at IS NULL"),
    )

    op.create_table(
        "income_certificate",
        sa.Column("company_id", sa.Uuid(), nullable=False),
        sa.Column("employee_id", sa.Uuid(), nullable=False),
        sa.Column("payout_id", sa.Uuid(), nullable=False),
        sa.Column("key_id", sa.String(length=32), nullable=False),
        sa.Column("payload", sa.Text(), nullable=False),
        sa.Column("sha256", sa.String(length=64), nullable=False),
        sa.Column("signature", sa.String(length=128), nullable=False),
        sa.Column("issued_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        *_timestamps(),
        sa.ForeignKeyConstraint(
            ["company_id"], ["company.id"], name=op.f("fk_income_certificate_company_id_company")
        ),
        sa.ForeignKeyConstraint(
            ["employee_id"],
            ["employee.id"],
            name=op.f("fk_income_certificate_employee_id_employee"),
        ),
        sa.ForeignKeyConstraint(
            ["payout_id"], ["payout.id"], name=op.f("fk_income_certificate_payout_id_payout")
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_income_certificate")),
    )
    for column in ("company_id", "employee_id", "payout_id"):
        op.create_index(
            op.f(f"ix_income_certificate_{column}"), "income_certificate", [column], unique=False
        )

    op.create_table(
        "zns_binding",
        sa.Column("employee_id", sa.Uuid(), nullable=False),
        sa.Column("name", sa.Text(), nullable=False),
        sa.Column("address", sa.Text(), nullable=True),
        sa.Column(
            "status",
            sa.Enum(
                "pending",
                "active",
                "changed",
                name="zns_binding_status",
                native_enum=False,
                create_constraint=True,
                length=32,
            ),
            nullable=False,
        ),
        sa.Column("checked_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("changed_at", sa.DateTime(timezone=True), nullable=True),
        *_timestamps(),
        sa.ForeignKeyConstraint(
            ["employee_id"],
            ["employee.id"],
            name=op.f("fk_zns_binding_employee_id_employee"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_zns_binding")),
        sa.UniqueConstraint("employee_id", name=op.f("uq_zns_binding_employee_id")),
    )


def downgrade() -> None:
    op.drop_table("zns_binding")
    for column in ("payout_id", "employee_id", "company_id"):
        op.drop_index(op.f(f"ix_income_certificate_{column}"), table_name="income_certificate")
    op.drop_table("income_certificate")
    op.drop_index(
        "uq_company_signing_key_active",
        table_name="company_signing_key",
        postgresql_where=sa.text("retired_at IS NULL"),
    )
    op.drop_index(op.f("ix_company_signing_key_company_id"), table_name="company_signing_key")
    op.drop_table("company_signing_key")
    op.drop_column("payout", "address_from_approval")
