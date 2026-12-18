# SPDX-License-Identifier: AGPL-3.0-or-later
import uuid
from datetime import datetime

from sqlalchemy import ForeignKey, Index, String, text
from sqlalchemy.orm import Mapped, mapped_column

from src.config.database import Base, IdMixin, TimestampMixin
from src.utils.encryption import EncryptedString


class CompanySigningKey(IdMixin, TimestampMixin, Base):
    """Ed25519 key that signs income certificates. Old keys stay to verify old documents."""

    __tablename__ = "company_signing_key"
    __table_args__ = (
        # **Important: two active keys would make it unclear which one signs
        Index(
            "uq_company_signing_key_active",
            "company_id",
            unique=True,
            postgresql_where=text("retired_at IS NULL"),
        ),
    )

    company_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("company.id"), index=True)
    key_id: Mapped[str] = mapped_column(String(32), unique=True)
    # Raw 32 bytes in base64, public by design
    public_key: Mapped[str] = mapped_column(String(64))
    # !Critically dangerous: whoever reads it can sign certificates in the name of the company
    private_key: Mapped[str] = mapped_column(EncryptedString)
    retired_at: Mapped[datetime | None]


class IncomeCertificate(IdMixin, TimestampMixin, Base):
    """A signed income certificate exactly as it was given to the employee."""

    __tablename__ = "income_certificate"

    company_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("company.id"), index=True)
    employee_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("employee.id"), index=True)
    payout_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("payout.id"), index=True)
    key_id: Mapped[str] = mapped_column(String(32))
    # Canonical JSON of the payload, encrypted: it holds the name and the amounts
    payload: Mapped[str] = mapped_column(EncryptedString)
    sha256: Mapped[str] = mapped_column(String(64))
    signature: Mapped[str] = mapped_column(String(128))
    issued_at: Mapped[datetime]
    expires_at: Mapped[datetime]
