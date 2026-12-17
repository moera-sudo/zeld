# SPDX-License-Identifier: AGPL-3.0-or-later
# Salary, priority and payout window of each employee.
import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from src.features.auth.service import CurrentAuth
from src.features.payroll.exceptions import SalarySettingNotFoundError
from src.features.payroll.models import SalarySetting
from src.features.payroll.schemas import SalarySettingRequest
from src.features.team import service as team_service


async def get_salary_setting(
    db: AsyncSession, company_id: uuid.UUID, employee_id: uuid.UUID
) -> SalarySetting:
    employee = await team_service.get_employee(db, company_id, employee_id)
    setting = await _find_salary_setting(db, employee.id)
    if setting is None:
        raise SalarySettingNotFoundError
    return setting


async def save_salary_setting(
    db: AsyncSession, auth: CurrentAuth, employee_id: uuid.UUID, data: SalarySettingRequest
) -> SalarySetting:
    """Create the settings or replace the existing ones."""
    # The lock stops two simultaneous requests from creating two settings
    employee = await team_service.get_employee(db, auth.company.id, employee_id, lock=True)
    setting = await _find_salary_setting(db, employee.id)
    if setting is None:
        setting = SalarySetting(employee_id=employee.id)
        db.add(setting)
    for field, value in data.model_dump().items():
        setattr(setting, field, value)
    team_service.add_employee_entry(db, employee, "salary.updated", auth.user.id)
    await db.commit()
    return setting


async def _find_salary_setting(db: AsyncSession, employee_id: uuid.UUID) -> SalarySetting | None:
    return await db.scalar(select(SalarySetting).where(SalarySetting.employee_id == employee_id))
