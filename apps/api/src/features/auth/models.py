# SPDX-License-Identifier: AGPL-3.0-or-later
import uuid
from datetime import datetime

from sqlalchemy import ForeignKey, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from src.config.database import Base, IdMixin, TimestampMixin, str_enum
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


class RefreshSession(IdMixin, TimestampMixin, Base):
    """One signed-in device. The refresh token is replaced on every use."""

    __tablename__ = "refresh_session"

    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("user.id"), index=True)
    token_hash: Mapped[str] = mapped_column(String(64))
    previous_token_hash: Mapped[str | None] = mapped_column(String(64))
    rotated_at: Mapped[datetime]
    expires_at: Mapped[datetime]
    password_confirmed_at: Mapped[datetime]
    revoked_at: Mapped[datetime | None]


class LoginThrottle(Base):
    """Failed password attempts per login. Unknown logins are counted too, so they look the same."""

    __tablename__ = "login_throttle"

    login: Mapped[str] = mapped_column(String(254), primary_key=True)
    failed_attempts: Mapped[int] = mapped_column(default=0)
    locked_until: Mapped[datetime | None]
