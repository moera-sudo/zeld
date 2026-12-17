# SPDX-License-Identifier: AGPL-3.0-or-later
import uuid
from datetime import UTC, datetime

from pydantic import SecretStr
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from src.features.auth.constants import Role
from src.features.auth.models import CompanyMember, User
from src.features.auth.service import create_user
from src.features.team.constants import AddressStatus, Currency
from src.features.team.models import Company, Employee, EmployeeAddress
from src.wallet.mock_chain import random_address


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


async def create_employee_user(session: AsyncSession, login: str, password: str) -> User:
    """Add a login with the employee role to the only existing company."""
    company = (await session.scalars(select(Company))).one()
    user = await create_user(session, login, SecretStr(password))
    session.add(CompanyMember(company_id=company.id, user_id=user.id, role=Role.EMPLOYEE))
    await session.commit()
    return user


async def create_verified_address(session: AsyncSession, employee_id: uuid.UUID) -> EmployeeAddress:
    now = datetime.now(UTC)
    address = EmployeeAddress(
        employee_id=employee_id,
        address=random_address(),
        status=AddressStatus.VERIFIED,
        code_hash="used",
        code_expires_at=now,
        attempts_left=5,
        verified_at=now,
    )
    session.add(address)
    await session.commit()
    return address
