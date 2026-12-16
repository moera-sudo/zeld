# SPDX-License-Identifier: AGPL-3.0-or-later
from uuid import UUID

from fastapi import APIRouter

from src.core.db import SessionDep
from src.core.exceptions import NotFoundError, UnauthorizedError, error_responses
from src.features.auth.dependencies import AccountantDep
from src.features.auth.exceptions import AccountantOnlyError
from src.features.payroll import service
from src.features.payroll.schemas import SalarySettingRequest, SalarySettingResponse

router = APIRouter(prefix="/payroll", tags=["Payroll settings"])
_ACCESS_ERRORS = (UnauthorizedError, AccountantOnlyError)


@router.get(
    "/employees/{employee_id}/salary-settings",
    response_model=SalarySettingResponse,
    summary="Get an employee's salary settings",
    description="Accountant only. The employee must belong to the accountant's company.",
    responses=error_responses(*_ACCESS_ERRORS, NotFoundError),
)
async def get_salary_settings(
    employee_id: UUID, auth: AccountantDep, session: SessionDep
) -> SalarySettingResponse:
    setting = await service.get_salary_setting(
        session, company_id=auth.company.id, employee_id=employee_id
    )
    return SalarySettingResponse(
        employee_id=setting.employee_id,
        amount=setting.amount,
        currency=setting.currency,
        priority=setting.priority,
        payout_date=setting.payout_date,
        payout_time=setting.payout_time,
        timezone=setting.timezone,
    )


@router.put(
    "/employees/{employee_id}/salary-settings",
    response_model=SalarySettingResponse,
    summary="Create or update an employee's salary settings",
    description=(
        "Accountant only. Stores a positive fiat salary, payment priority and a future local "
        "payout window. The salary amount is encrypted at rest."
    ),
    responses=error_responses(*_ACCESS_ERRORS, NotFoundError),
)
async def put_salary_settings(
    employee_id: UUID,
    body: SalarySettingRequest,
    auth: AccountantDep,
    session: SessionDep,
) -> SalarySettingResponse:
    setting = await service.save_salary_setting(
        session,
        company_id=auth.company.id,
        employee_id=employee_id,
        data=body,
    )
    return SalarySettingResponse(
        employee_id=setting.employee_id,
        amount=setting.amount,
        currency=setting.currency,
        priority=setting.priority,
        payout_date=setting.payout_date,
        payout_time=setting.payout_time,
        timezone=setting.timezone,
    )
