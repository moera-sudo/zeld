# SPDX-License-Identifier: AGPL-3.0-or-later
from httpx import AsyncClient
from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from src.features.team.models import Company, Employee
from tests import factories
from tests.helpers import sign_in


async def test_employee_cannot_read_another_employees_data(
    accountant: AsyncClient, session: AsyncSession
) -> None:
    company = (await session.scalars(select(Company))).one()
    employee_a = await factories.create_employee(session, company, "Employee A")
    employee_b = await factories.create_employee(session, company, "Employee B")
    user_a = await factories.create_employee_user(session, "employee-a", "employee-password-a")
    user_b = await factories.create_employee_user(session, "employee-b", "employee-password-b")
    address_a = await factories.create_verified_address(session, employee_a.id)
    address_b = await factories.create_verified_address(session, employee_b.id)
    await session.execute(
        update(Employee)
        .where(Employee.id == employee_a.id)
        .values(user_id=user_a.id)
    )
    await session.execute(
        update(Employee)
        .where(Employee.id == employee_b.id)
        .values(user_id=user_b.id)
    )
    await session.commit()

    await sign_in(accountant, "employee-a", "employee-password-a")

    profile = await accountant.get(
        "/api/employee/me", params={"employee_id": str(employee_b.id)}
    )
    assert profile.status_code == 200, profile.text
    assert profile.json()["full_name"] == "Employee A"

    address = await accountant.get(
        "/api/employee/address", params={"employee_id": str(employee_b.id)}
    )
    assert address.status_code == 200, address.text
    assert address.json()["address"] == address_a.address
    assert address.json()["address"] != address_b.address
