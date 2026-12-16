# SPDX-License-Identifier: AGPL-3.0-or-later
import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from src.core.exceptions import NotFoundError
from src.features.payroll.models import SalarySetting
from src.features.payroll.schemas import SalarySettingRequest
from src.features.team.models import Employee


async def get_salary_setting(
    session: AsyncSession, *, company_id: uuid.UUID, employee_id: uuid.UUID
) -> SalarySetting:
    setting = (
        await session.execute(
            select(SalarySetting)
            .join(Employee, Employee.id == SalarySetting.employee_id)
            .where(Employee.id == employee_id, Employee.company_id == company_id)
        )
    ).scalar_one_or_none()
    if setting is None:
        raise NotFoundError("Employee or salary settings not found")
    return setting


async def save_salary_setting(
    session: AsyncSession,
    *,
    company_id: uuid.UUID,
    employee_id: uuid.UUID,
    data: SalarySettingRequest,
) -> SalarySetting:
    employee = (
        await session.execute(
            select(Employee).where(
                Employee.id == employee_id,
                Employee.company_id == company_id,
            )
        )
    ).scalar_one_or_none()
    if employee is None:
        raise NotFoundError("Employee not found")

    setting = (
        await session.execute(
            select(SalarySetting).where(SalarySetting.employee_id == employee_id)
        )
    ).scalar_one_or_none()
    if setting is None:
        setting = SalarySetting(employee_id=employee_id)
        session.add(setting)

    setting.amount = data.amount
    setting.currency = data.currency
    setting.priority = data.priority
    setting.payout_date = data.payout_date
    setting.payout_time = data.payout_time
    setting.timezone = data.timezone
    await session.commit()
    await session.refresh(setting)
    return setting

