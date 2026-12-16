# SPDX-License-Identifier: AGPL-3.0-or-later
import uuid
from datetime import datetime

from sqlalchemy import ForeignKey, Index, String, UniqueConstraint, text
from sqlalchemy.orm import Mapped, mapped_column

from src.config.database import Base, IdMixin, TimestampMixin, str_enum
from src.features.team.constants import AddressStatus, Currency, EmployeeStatus
from src.utils.encryption import EncryptedString


class Company(IdMixin, TimestampMixin, Base):
    """A team with its own shielded account. The MVP creates exactly one per installation."""

    __tablename__ = "company"

    name: Mapped[str] = mapped_column(String(200))
    currency: Mapped[Currency] = mapped_column(str_enum(Currency, "currency"))
    # IANA name, e.g. Asia/Almaty
    timezone: Mapped[str] = mapped_column(String(64))
    # Account inside zeld-wallet, empty until the wallet is created
    wallet_account_id: Mapped[str | None] = mapped_column(String(64), unique=True)
    # Base of invite links, scheme and host without a trailing slash
    public_url: Mapped[str | None] = mapped_column(String(255))
    # Day of month when the scheduler starts payouts, 1 to 28
    payout_day: Mapped[int] = mapped_column(default=1, server_default="1")
    setup_completed_at: Mapped[datetime | None]


class Employee(IdMixin, TimestampMixin, Base):
    """A person on the team. Salary and priority live in the payroll feature."""

    __tablename__ = "employee"
    __table_args__ = (UniqueConstraint("company_id", "user_id"),)

    company_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("company.id"))
    # Empty until the employee registers through an invite
    user_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("user.id"), index=True)
    full_name: Mapped[str] = mapped_column(EncryptedString)
    nickname: Mapped[str | None] = mapped_column(String(64))
    job_title: Mapped[str | None] = mapped_column(String(120))
    status: Mapped[EmployeeStatus] = mapped_column(
        str_enum(EmployeeStatus, "status"), default=EmployeeStatus.INVITED
    )


class EmployeeAddress(IdMixin, TimestampMixin, Base):
    """One check of a payout address. Old rows stay as the history and limit new transfers."""

    __tablename__ = "employee_address"
    __table_args__ = (
        # **Important: two confirmed addresses would make the payout recipient ambiguous
        Index(
            "uq_employee_address_verified",
            "employee_id",
            unique=True,
            postgresql_where=text("status = 'verified'"),
        ),
    )

    employee_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("employee.id"), index=True)
    address: Mapped[str] = mapped_column(EncryptedString)
    status: Mapped[AddressStatus] = mapped_column(
        str_enum(AddressStatus, "status"), default=AddressStatus.PENDING
    )
    # Argon2: a fast hash of six digits can be reversed in a moment
    code_hash: Mapped[str] = mapped_column(String(255))
    code_expires_at: Mapped[datetime]
    attempts_left: Mapped[int]
    verified_at: Mapped[datetime | None]
