# SPDX-License-Identifier: AGPL-3.0-or-later
from fastapi import Depends
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from src.config.database import get_db
from src.dependencies import require_employee
from src.features.auth.service import CurrentAuth
from src.features.team.exceptions import EmployeeNotFoundError
from src.features.team.models import Employee


async def get_current_employee(
    auth: CurrentAuth = Depends(require_employee), db: AsyncSession = Depends(get_db)
) -> Employee:
    """The employee who makes the request. Filter every query of the cabinet by its id."""
    employee = await db.scalar(
        select(Employee).where(
            Employee.user_id == auth.user.id, Employee.company_id == auth.company.id
        )
    )
    if employee is None:
        raise EmployeeNotFoundError
    return employee
