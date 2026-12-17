# SPDX-License-Identifier: AGPL-3.0-or-later
import uuid
from datetime import date, datetime, time
from decimal import Decimal
from enum import StrEnum

from sqlalchemy import CheckConstraint, ForeignKey, Numeric, String, Time, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from src.config.database import Base, IdMixin, TimestampMixin, str_enum
from src.features.team.constants import Currency
from src.utils.encryption import EncryptedDecimal


class SalarySetting(IdMixin, TimestampMixin, Base):
    """An employee's salary and the next local payout window."""

    __tablename__ = "salary_setting"
    __table_args__ = (
        UniqueConstraint("employee_id"),
        CheckConstraint("priority >= 1 AND priority <= 1000", name="priority_range"),
    )

    employee_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("employee.id", ondelete="CASCADE"))
    amount: Mapped[Decimal] = mapped_column(EncryptedDecimal)
    currency: Mapped[Currency] = mapped_column(str_enum(Currency, "salary_currency"))
    priority: Mapped[int] = mapped_column()
    payout_date: Mapped[date] = mapped_column()
    payout_time: Mapped[time] = mapped_column(Time(timezone=False))
    timezone: Mapped[str] = mapped_column(String(64))


class PayrollPeriodStatus(StrEnum):
    DRAFT = "draft"
    APPROVED = "approved"
    PROCESSING = "processing"
    COMPLETED = "completed"
    PARTIAL = "partial"


class PayrollPeriod(IdMixin, TimestampMixin, Base):
    __tablename__ = "payroll_period"
    __table_args__ = (
        UniqueConstraint("company_id", "period_start", "period_end"),
        CheckConstraint("period_end >= period_start", name="period_dates"),
    )

    company_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("company.id"), index=True)
    period_start: Mapped[date] = mapped_column()
    period_end: Mapped[date] = mapped_column()
    status: Mapped[PayrollPeriodStatus] = mapped_column(
        str_enum(PayrollPeriodStatus, "payroll_period_status"), default=PayrollPeriodStatus.DRAFT
    )
    approved_by_user_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("user.id"))
    approved_at: Mapped[datetime | None]
    processing_started_at: Mapped[datetime | None]
    completed_at: Mapped[datetime | None]
    excluded_payee_count: Mapped[int] = mapped_column(default=0, server_default="0")


class PayrollPeriodRate(IdMixin, Base):
    __tablename__ = "payroll_period_rate"
    __table_args__ = (UniqueConstraint("period_id", "currency"),)

    period_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("payroll_period.id", ondelete="CASCADE"), index=True
    )
    currency: Mapped[Currency] = mapped_column(str_enum(Currency, "period_rate_currency"))
    fiat_per_zec: Mapped[Decimal] = mapped_column(Numeric(24, 12))
    observed_at: Mapped[datetime]
    source: Mapped[str] = mapped_column(String(128))
