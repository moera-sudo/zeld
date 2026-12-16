# SPDX-License-Identifier: AGPL-3.0-or-later
from sqlalchemy.ext.asyncio import AsyncSession

from src.features.team.constants import Currency
from src.features.team.models import Company, Employee


async def create_company(session: AsyncSession, name: str = "Acme") -> Company:
    company = Company(name=name, currency=Currency.USD, timezone="Asia/Almaty")
    session.add(company)
    await session.commit()
    return company


async def create_employee(
    session: AsyncSession, company: Company, full_name: str = "Test Person"
) -> Employee:
    employee = Employee(company_id=company.id, full_name=full_name)
    session.add(employee)
    await session.commit()
    return employee
