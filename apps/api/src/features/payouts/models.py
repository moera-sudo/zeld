# SPDX-License-Identifier: AGPL-3.0-or-later
import uuid
from datetime import datetime
from decimal import Decimal

from sqlalchemy import ForeignKey, Integer, Numeric, String
from sqlalchemy.orm import Mapped, mapped_column

from src.config.database import Base, IdMixin, TimestampMixin, str_enum
from src.features.payouts.constants import PayoutKind, PayoutStatus
from src.features.team.constants import Currency
from src.utils.encryption import EncryptedDecimal, EncryptedInteger, EncryptedString


class Payout(IdMixin, TimestampMixin, Base):
    """One payment to one employee, at most one transaction on the network."""

    __tablename__ = "payout"

    company_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("company.id"), index=True)
    employee_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("employee.id"), index=True)
    period_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("payroll_period.id", ondelete="SET NULL"), index=True
    )
    kind: Mapped[PayoutKind] = mapped_column(str_enum(PayoutKind, "kind"))
    # **Important: protects against paying twice, both here and inside the wallet
    idempotency_key: Mapped[str] = mapped_column(String(200), unique=True)
    # Frozen when a payroll period is approved. Smaller values are paid first.
    priority: Mapped[int] = mapped_column(Integer, default=1000, server_default="1000")

    amount_zat: Mapped[int] = mapped_column(EncryptedInteger)
    fiat_amount: Mapped[Decimal] = mapped_column(EncryptedDecimal)
    currency: Mapped[Currency] = mapped_column(str_enum(Currency, "currency"))
    # Price of 1 ZEC used for this payout
    rate: Mapped[Decimal] = mapped_column(Numeric(24, 12))
    rate_observed_at: Mapped[datetime | None]
    rate_source: Mapped[str] = mapped_column(String(128), default="legacy")
    network_fee_zat: Mapped[int | None] = mapped_column(EncryptedInteger, default=0)
    memo: Mapped[str] = mapped_column(EncryptedString)
    # Confirmed address of the employee, taken at the moment of the first sending
    address: Mapped[str | None] = mapped_column(EncryptedString)
    # True when `address` was frozen at approval: a later address change does not redirect it
    address_from_approval: Mapped[bool] = mapped_column(default=False, server_default="false")
    # True as soon as the wallet may know the payout: a changed amount could be a second payment
    is_frozen: Mapped[bool] = mapped_column(default=False)

    status: Mapped[PayoutStatus] = mapped_column(
        str_enum(PayoutStatus, "status"), default=PayoutStatus.PENDING, index=True
    )
    error_code: Mapped[str | None] = mapped_column(String(64))
    txid: Mapped[str | None] = mapped_column(String(64))
    # Number of the transaction, grows when an expired one is replaced
    attempt: Mapped[int] = mapped_column(default=0)
    started_at: Mapped[datetime | None]
    sent_at: Mapped[datetime | None]
    confirmed_at: Mapped[datetime | None]
