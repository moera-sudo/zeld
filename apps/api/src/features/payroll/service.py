# SPDX-License-Identifier: AGPL-3.0-or-later
# Salary, priority and payout window of each employee.
import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from src.exceptions import NotFoundError
from src.features.payroll.models import SalarySetting
from src.features.payroll.schemas import SalarySettingRequest
from src.features.team.models import Employee


async def get_salary_setting(
    db: AsyncSession, company_id: uuid.UUID, employee_id: uuid.UUID
) -> SalarySetting:
    setting = await db.scalar(
        select(SalarySetting)
        .join(Employee, Employee.id == SalarySetting.employee_id)
        .where(Employee.id == employee_id, Employee.company_id == company_id)
    )
    if setting is None:
        raise NotFoundError("Employee or salary settings not found")
    return setting


async def save_salary_setting(
    db: AsyncSession, company_id: uuid.UUID, employee_id: uuid.UUID, data: SalarySettingRequest
) -> SalarySetting:
    """Create the settings or replace the existing ones."""
    employee = await db.scalar(
        select(Employee).where(Employee.id == employee_id, Employee.company_id == company_id)
    )
    if employee is None:
        raise NotFoundError("Employee not found")

    setting = await db.scalar(select(SalarySetting).where(SalarySetting.employee_id == employee_id))
    if setting is None:
        setting = SalarySetting(employee_id=employee_id)
        db.add(setting)
    for field, value in data.model_dump().items():
        setattr(setting, field, value)
    await db.commit()
    await db.refresh(setting)
    return setting
