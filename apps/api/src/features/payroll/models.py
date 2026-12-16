# SPDX-License-Identifier: AGPL-3.0-or-later
import uuid
from datetime import date, time
from decimal import Decimal

from sqlalchemy import CheckConstraint, ForeignKey, String, Time, UniqueConstraint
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
