# SPDX-License-Identifier: AGPL-3.0-or-later
# Writes the operation journal.
import logging
import uuid
from datetime import UTC, date, datetime, time
from typing import Any

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from src.features.journal.exceptions import InvalidJournalFilterError, SensitiveDetailsError
from src.features.journal.models import JournalEntry
from src.features.team.exceptions import EmployeeNotFoundError
from src.features.team.models import Employee
from src.utils.redaction import is_sensitive_key

logger = logging.getLogger(__name__)


def add_entry(
    db: AsyncSession,
    company_id: uuid.UUID,
    action: str,
    *,
    user_id: uuid.UUID | None = None,
    entity: str = "company",
    entity_id: uuid.UUID | None = None,
    details: dict[str, Any] | None = None,
) -> None:
    """Does not commit, so the entry is saved only together with the action itself."""
    details = details or {}
    _reject_sensitive_details(details)
    if entity == "company":
        entity_id = company_id
    db.add(
        JournalEntry(
            company_id=company_id,
            # Empty for actions of the system, e.g. the scheduler
            actor_user_id=user_id,
            action=action,
            entity=entity,
            entity_id=entity_id,
            details=details,
        )
    )
    logger.info("Journal entry: %s, %s %s", action, entity, entity_id)


def _reject_sensitive_details(value: Any) -> None:
    if isinstance(value, dict):
        for key, nested in value.items():
            if is_sensitive_key(str(key)):
                raise SensitiveDetailsError(f"Journal details must not contain '{key}'")
            _reject_sensitive_details(nested)
    elif isinstance(value, list | tuple):
        for nested in value:
            _reject_sensitive_details(nested)


def filters(
    company_id: uuid.UUID,
    date_from: date | None,
    date_to: date | None,
    employee_id: uuid.UUID | None,
) -> list[Any]:
    conditions: list[Any] = [JournalEntry.company_id == company_id]
    if date_from is not None:
        conditions.append(
            JournalEntry.created_at >= datetime.combine(date_from, time.min, tzinfo=UTC)
        )
    if date_to is not None:
        conditions.append(
            JournalEntry.created_at <= datetime.combine(date_to, time.max, tzinfo=UTC)
        )
    if employee_id is not None:
        conditions.extend(
            [JournalEntry.entity == "employee", JournalEntry.entity_id == employee_id]
        )
    return conditions


async def validate_employee(
    db: AsyncSession, company_id: uuid.UUID, employee_id: uuid.UUID
) -> None:
    employee = await db.scalar(
        select(Employee.id).where(Employee.id == employee_id, Employee.company_id == company_id)
    )
    if employee is None:
        raise EmployeeNotFoundError


async def list_entries(
    db: AsyncSession,
    company_id: uuid.UUID,
    *,
    date_from: date | None,
    date_to: date | None,
    employee_id: uuid.UUID | None,
    page: int,
    page_size: int,
) -> tuple[list[JournalEntry], int]:
    if date_from is not None and date_to is not None and date_from > date_to:
        raise InvalidJournalFilterError
    if employee_id is not None:
        await validate_employee(db, company_id, employee_id)
    conditions = filters(company_id, date_from, date_to, employee_id)
    total = await db.scalar(select(func.count()).select_from(JournalEntry).where(*conditions))
    entries = await db.scalars(
        select(JournalEntry)
        .where(*conditions)
        .order_by(JournalEntry.created_at.desc(), JournalEntry.id.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
    )
    return list(entries), total or 0
