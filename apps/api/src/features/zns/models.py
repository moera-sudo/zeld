# SPDX-License-Identifier: AGPL-3.0-or-later
import uuid
from datetime import datetime

from sqlalchemy import ForeignKey, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from src.config.database import Base, IdMixin, TimestampMixin, str_enum
from src.features.zns.constants import ZnsBindingStatus
from src.utils.encryption import EncryptedString


class ZnsBinding(IdMixin, TimestampMixin, Base):
    """A ZNS name of an employee and the address it pointed to at the last check."""

    __tablename__ = "zns_binding"
    __table_args__ = (UniqueConstraint("employee_id"),)

    employee_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("employee.id", ondelete="CASCADE"))
    # Encrypted: the name ties a public on-chain identity to a person on the payroll
    name: Mapped[str] = mapped_column(EncryptedString)
    # Empty when the name no longer resolves
    address: Mapped[str | None] = mapped_column(EncryptedString)
    status: Mapped[ZnsBindingStatus] = mapped_column(
        str_enum(ZnsBindingStatus, "zns_binding_status"), default=ZnsBindingStatus.PENDING
    )
    checked_at: Mapped[datetime]
    changed_at: Mapped[datetime | None]
