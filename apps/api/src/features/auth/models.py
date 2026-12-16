# SPDX-License-Identifier: AGPL-3.0-or-later
import uuid

from sqlalchemy import ForeignKey, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from src.core.db import Base, IdMixin, TimestampMixin, str_enum
from src.features.auth.constants import Role


class User(IdMixin, TimestampMixin, Base):
    """A login. What the user may do is defined by CompanyMember, not here."""

    __tablename__ = "user"

    # Stored lowercase, normalized by the service
    login: Mapped[str] = mapped_column(String(254), unique=True)
    password_hash: Mapped[str] = mapped_column(String(255))
    is_active: Mapped[bool] = mapped_column(default=True, server_default="true")


class CompanyMember(IdMixin, TimestampMixin, Base):
    """Role of a user inside one company. One user may serve several companies later."""

    __tablename__ = "company_member"
    __table_args__ = (UniqueConstraint("company_id", "user_id"),)

    company_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("company.id"))
    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("user.id"), index=True)
    role: Mapped[Role] = mapped_column(str_enum(Role, "role"))
