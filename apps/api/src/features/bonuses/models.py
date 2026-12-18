# SPDX-License-Identifier: AGPL-3.0-or-later
import uuid
from datetime import datetime
from decimal import Decimal

from sqlalchemy import ForeignKey
from sqlalchemy.orm import Mapped, mapped_column

from src.config.database import Base, IdMixin, TimestampMixin, str_enum
from src.features.bonuses.constants import BonusStatus
from src.features.team.constants import Currency
from src.utils.encryption import EncryptedDecimal, EncryptedString


class Bonus(IdMixin, TimestampMixin, Base):
    """A one-time payment. Its id is the idempotency key of the payout: bonus:{id}."""

    __tablename__ = "bonus"

    company_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("company.id"), index=True)
    employee_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("employee.id"), index=True)
    amount: Mapped[Decimal] = mapped_column(EncryptedDecimal)
    currency: Mapped[Currency] = mapped_column(str_enum(Currency, "bonus_currency"))
    reason: Mapped[str | None] = mapped_column(EncryptedString)
    status: Mapped[BonusStatus] = mapped_column(
        str_enum(BonusStatus, "bonus_status"), default=BonusStatus.DRAFT
    )
    created_by_user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("user.id"))
    approved_by_user_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("user.id"))
    approved_at: Mapped[datetime | None]
    payout_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("payout.id"))
