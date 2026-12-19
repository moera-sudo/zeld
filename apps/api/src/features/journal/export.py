# SPDX-License-Identifier: AGPL-3.0-or-later
# The journal as an Excel workbook: readable actions, names instead of ids, local time.
import uuid
from collections.abc import AsyncIterator
from datetime import UTC, date, datetime
from typing import Any
from zoneinfo import ZoneInfo

from sqlalchemy import and_, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from src.features.auth.models import User
from src.features.journal.models import JournalEntry
from src.features.journal.service import filters
from src.features.team.models import Company, Employee
from src.utils.xlsx import Column, Format, Sheet, build_workbook

BATCH_SIZE = 500
SYSTEM_ACTOR = "System"


async def build_journal_workbook(
    db: AsyncSession,
    company: Company,
    *,
    date_from: date | None,
    date_to: date | None,
    employee_id: uuid.UUID | None,
) -> bytes:
    """Newest entries first, the same filters as the journal page."""
    zone = ZoneInfo(company.timezone)
    entries = [
        entry async for entry in _entries(db, filters(company.id, date_from, date_to, employee_id))
    ]
    employees = await _employee_names(db, company.id)
    actors = await _actor_names(db, {entry.actor_user_id for entry in entries}, employees)

    rows = [
        [
            entry.created_at.astimezone(zone),
            humanize(entry.action),
            _subject(entry, employees),
            actors.get(entry.actor_user_id, SYSTEM_ACTOR) if entry.actor_user_id else SYSTEM_ACTOR,
            describe_details(entry.details),
            entry.action,
            str(entry.entity_id or ""),
            str(entry.id),
        ]
        for entry in entries
    ]
    now = datetime.now(UTC).astimezone(zone)
    employee_filter = employees.get(employee_id, "unknown") if employee_id else "all employees"
    sheet = Sheet(
        name="Journal",
        title="Zeld journal",
        notes=[
            f"Exported {now:%Y-%m-%d %H:%M}, times in {company.timezone}",
            f"Dates: {_date_range(date_from, date_to)} · Employee: {employee_filter} · "
            f"{len(rows)} entries",
        ],
        columns=[
            Column(f"Time ({company.timezone})", 19, Format.DATETIME),
            Column("Action", 28),
            Column("Subject", 28),
            Column("Performed by", 26),
            Column("Details", 40, Format.WRAP),
            Column("Action code", 26, Format.CODE),
            Column("Subject ID", 38, Format.CODE),
            Column("Entry ID", 38, Format.CODE),
        ],
        rows=rows,
    )
    return build_workbook([sheet])


def humanize(code: str) -> str:
    """payroll_period.approved -> Payroll period approved."""
    words = code.replace(".", " ").replace("_", " ").split()
    return " ".join(words).capitalize()


def describe_details(details: dict[str, Any] | None) -> str:
    """{"fields": ["name", "title"]} -> fields: name, title. Nested values stay readable."""
    if not details:
        return ""
    parts = (f"{humanize(str(key)).lower()}: {_value(value)}" for key, value in details.items())
    return "; ".join(parts)


def _value(value: Any) -> str:
    if isinstance(value, dict):
        return ", ".join(f"{key} {_value(nested)}" for key, nested in value.items())
    if isinstance(value, list | tuple):
        return ", ".join(_value(item) for item in value)
    if value is None:
        return "—"
    return str(value)


def _subject(entry: JournalEntry, employees: dict[uuid.UUID, str]) -> str:
    if entry.entity == "company":
        return "Company"
    label = humanize(entry.entity)
    if entry.entity == "employee" and entry.entity_id in employees:
        return f"{label}: {employees[entry.entity_id]}"
    return label


def _date_range(date_from: date | None, date_to: date | None) -> str:
    if date_from is None and date_to is None:
        return "all"
    start = date_from.isoformat() if date_from else "start"
    end = date_to.isoformat() if date_to else "today"
    return f"{start} to {end}"


async def _entries(db: AsyncSession, conditions: list[Any]) -> AsyncIterator[JournalEntry]:
    # Bounded batches, so a long journal is not loaded by one query
    last: tuple[datetime, uuid.UUID] | None = None
    while True:
        batch_conditions = list(conditions)
        if last is not None:
            created_at, entry_id = last
            batch_conditions.append(
                or_(
                    JournalEntry.created_at < created_at,
                    and_(JournalEntry.created_at == created_at, JournalEntry.id < entry_id),
                )
            )
        batch = list(
            await db.scalars(
                select(JournalEntry)
                .where(*batch_conditions)
                .order_by(JournalEntry.created_at.desc(), JournalEntry.id.desc())
                .limit(BATCH_SIZE)
            )
        )
        if not batch:
            return
        for entry in batch:
            yield entry
        last = (batch[-1].created_at, batch[-1].id)


async def _employee_names(db: AsyncSession, company_id: uuid.UUID) -> dict[uuid.UUID, str]:
    employees = await db.scalars(select(Employee).where(Employee.company_id == company_id))
    return {employee.id: employee.full_name for employee in employees}


async def _actor_names(
    db: AsyncSession, user_ids: set[uuid.UUID | None], employees: dict[uuid.UUID, str]
) -> dict[uuid.UUID, str]:
    """Employees by their name, everyone else, i.e. the accountant, by the login."""
    ids = {user_id for user_id in user_ids if user_id is not None}
    if not ids:
        return {}
    names: dict[uuid.UUID, str] = {}
    linked = await db.execute(
        select(Employee.user_id, Employee.id).where(Employee.user_id.in_(ids))
    )
    for user_id, employee_id in linked:
        names[user_id] = employees.get(employee_id, "Employee")
    users = await db.execute(select(User.id, User.login).where(User.id.in_(ids)))
    for user_id, login in users:
        names.setdefault(user_id, f"Accountant ({login})")
    return names
