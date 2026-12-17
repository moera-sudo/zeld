# SPDX-License-Identifier: AGPL-3.0-or-later
import asyncio
from datetime import date, timedelta
from decimal import Decimal

import pytest
from httpx import AsyncClient
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from src.features.journal.models import JournalEntry
from src.features.payroll.models import SalarySetting
from src.features.team.constants import Currency
from src.features.team.models import Company, Employee
from tests.factories import create_company, create_employee


async def _new_employee(
    session_factory: async_sessionmaker[AsyncSession],
) -> tuple[Company, Employee]:
    async with session_factory() as session:
        company = (await session.scalars(select(Company))).one()
        employee = await create_employee(session, company)
        return company, employee


def _valid_body() -> dict[str, object]:
    return {
        "amount": "1250.50",
        "currency": Currency.USD,
        "priority": 2,
        "payout_date": (date.today() + timedelta(days=1)).isoformat(),
        "payout_time": "23:59:00",
        "timezone": "Asia/Almaty",
    }


async def test_salary_setting_can_be_created_and_read(
    new_company: AsyncClient,
    session_factory: async_sessionmaker[AsyncSession],
) -> None:
    _, employee = await _new_employee(session_factory)
    url = f"/api/payroll/employees/{employee.id}/salary-settings"

    saved = await new_company.put(url, json=_valid_body())
    assert saved.status_code == 200
    assert saved.json()["amount"] == "1250.50"
    assert saved.json()["currency"] == Currency.USD
    assert saved.json()["priority"] == 2

    loaded = await new_company.get(url)
    assert loaded.status_code == 200
    assert loaded.json() == saved.json()

    async with session_factory() as session:
        setting = (await session.scalars(select(SalarySetting))).one()
        assert setting.amount == Decimal("1250.50")


@pytest.mark.parametrize(
    "changes",
    [
        {"amount": "0"},
        {"amount": "-1"},
        {"payout_date": (date.today() - timedelta(days=1)).isoformat()},
        {"timezone": "Not/A_Timezone"},
    ],
)
async def test_salary_setting_rejects_invalid_values(
    new_company: AsyncClient,
    session_factory: async_sessionmaker[AsyncSession],
    changes: dict[str, object],
) -> None:
    _, employee = await _new_employee(session_factory)
    body = _valid_body() | changes

    response = await new_company.put(
        f"/api/payroll/employees/{employee.id}/salary-settings", json=body
    )

    assert response.status_code == 422


async def test_salary_setting_cannot_cross_company_boundary(
    new_company: AsyncClient,
    session_factory: async_sessionmaker[AsyncSession],
) -> None:
    async with session_factory() as session:
        company = await create_company(session, "Other company")
        employee = await create_employee(session, company)

    url = f"/api/payroll/employees/{employee.id}/salary-settings"
    assert (await new_company.get(url)).status_code == 404
    assert (await new_company.put(url, json=_valid_body())).status_code == 404


async def test_missing_salary_setting(
    new_company: AsyncClient, session_factory: async_sessionmaker[AsyncSession]
) -> None:
    _, employee = await _new_employee(session_factory)
    response = await new_company.get(f"/api/payroll/employees/{employee.id}/salary-settings")
    assert (response.status_code, response.json()["code"]) == (404, "salary_setting_not_found")


async def test_simultaneous_saves_are_recorded_without_the_amount(
    new_company: AsyncClient, session_factory: async_sessionmaker[AsyncSession]
) -> None:
    _, employee = await _new_employee(session_factory)
    url = f"/api/payroll/employees/{employee.id}/salary-settings"
    responses = await asyncio.gather(*(new_company.put(url, json=_valid_body()) for _ in range(3)))
    assert [response.status_code for response in responses] == [200, 200, 200]

    async with session_factory() as session:
        assert len((await session.scalars(select(SalarySetting))).all()) == 1
        query = select(JournalEntry).where(JournalEntry.action == "salary.updated")
        entries = (await session.scalars(query)).all()
    assert [(entry.entity_id, entry.details) for entry in entries] == [(employee.id, {})] * 3
