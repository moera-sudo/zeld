# SPDX-License-Identifier: AGPL-3.0-or-later
import uuid
from datetime import datetime

from sqlalchemy import ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column

from src.config.database import Base, IdMixin, TimestampMixin


class Invite(IdMixin, TimestampMixin, Base):
    """The only valid invite of an employee: a new one replaces it, a used one is deleted."""

    __tablename__ = "invite"

    employee_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("employee.id"), unique=True)
    token_hash: Mapped[str] = mapped_column(String(64), unique=True)
    expires_at: Mapped[datetime]
    # Both are empty until the link is used, after that only this token works
    registration_token_hash: Mapped[str | None] = mapped_column(String(64), unique=True)
    registration_expires_at: Mapped[datetime | None]
