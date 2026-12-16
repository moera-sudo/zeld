# SPDX-License-Identifier: AGPL-3.0-or-later
# Async SQLAlchemy engine, session factory and base classes for ORM models.
import uuid
from collections.abc import AsyncGenerator
from datetime import datetime
from enum import StrEnum

from sqlalchemy import DateTime, Enum, MetaData, func
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column

from src.config.settings import get_settings

# **Important: hide_parameters keeps row values out of exceptions and logs
engine = create_async_engine(
    get_settings().database_url.get_secret_value(), pool_pre_ping=True, hide_parameters=True
)
AsyncSessionLocal = async_sessionmaker(engine, expire_on_commit=False)


class Base(DeclarativeBase):
    # Predictable constraint names, migrations need them to change or drop a constraint
    metadata = MetaData(
        naming_convention={
            "ix": "ix_%(column_0_label)s",
            "uq": "uq_%(table_name)s_%(column_0_N_name)s",
            "ck": "ck_%(table_name)s_%(constraint_name)s",
            "fk": "fk_%(table_name)s_%(column_0_name)s_%(referred_table_name)s",
            "pk": "pk_%(table_name)s",
        }
    )
    type_annotation_map = {datetime: DateTime(timezone=True)}  # noqa: RUF012


class IdMixin:
    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)


class TimestampMixin:
    created_at: Mapped[datetime] = mapped_column(server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(server_default=func.now(), onupdate=func.now())


def str_enum(enum_class: type[StrEnum], name: str) -> Enum:
    """Store a StrEnum as text with a CHECK constraint, easy to extend in migrations."""
    return Enum(
        enum_class,
        name=name,
        native_enum=False,
        create_constraint=True,
        length=32,
        values_callable=lambda members: [member.value for member in members],
    )


async def get_db() -> AsyncGenerator[AsyncSession]:
    """Database session for one request. Services commit, everything else is rolled back."""
    async with AsyncSessionLocal() as db:
        yield db
