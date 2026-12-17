# SPDX-License-Identifier: AGPL-3.0-or-later
# Salary settings of employees, for the accountant only.
from uuid import UUID

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from src.config.database import get_db
from src.dependencies import require_accountant
from src.exceptions import UnauthorizedError, error_responses
from src.features.auth.exceptions import AccountantOnlyError
from src.features.auth.service import CurrentAuth
from src.features.payroll import service as payroll_service
from src.features.payroll.exceptions import SalarySettingNotFoundError
from src.features.payroll.schemas import SalarySettingRequest, SalarySettingResponse
from src.features.team.exceptions import EmployeeNotFoundError

router = APIRouter(prefix="/payroll", tags=["Payroll settings"])

access_errors = (UnauthorizedError, AccountantOnlyError)


@router.get(
    "/employees/{employee_id}/salary-settings",
    response_model=SalarySettingResponse,
    summary="Get an employee's salary settings",
    description="Accountant only. The employee must belong to the accountant's company.",
    responses=error_responses(*access_errors, EmployeeNotFoundError, SalarySettingNotFoundError),
)
async def get_salary_settings(
    employee_id: UUID,
    auth: CurrentAuth = Depends(require_accountant),
    db: AsyncSession = Depends(get_db),
) -> SalarySettingResponse:
    setting = await payroll_service.get_salary_setting(db, auth.company.id, employee_id)
    return SalarySettingResponse.model_validate(setting)


@router.put(
    "/employees/{employee_id}/salary-settings",
    response_model=SalarySettingResponse,
    summary="Create or update an employee's salary settings",
    description=(
        "Accountant only. Stores a positive fiat salary, payment priority and a future local "
        "payout window. The salary amount is encrypted at rest."
    ),
    responses=error_responses(*access_errors, EmployeeNotFoundError),
)
async def save_salary_settings(
    employee_id: UUID,
    payload: SalarySettingRequest,
    auth: CurrentAuth = Depends(require_accountant),
    db: AsyncSession = Depends(get_db),
) -> SalarySettingResponse:
    setting = await payroll_service.save_salary_setting(db, auth, employee_id, payload)
    return SalarySettingResponse.model_validate(setting)
