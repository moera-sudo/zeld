# SPDX-License-Identifier: AGPL-3.0-or-later
# Employees of the company, for the accountant only.
from uuid import UUID

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from src.config.database import get_db
from src.dependencies import get_wallet, require_accountant, require_recent_accountant
from src.exceptions import UnauthorizedError, error_responses
from src.features.auth.exceptions import AccountantOnlyError, PasswordConfirmationRequiredError
from src.features.auth.service import CurrentAuth
from src.features.team import dismissal
from src.features.team import service as team_service
from src.features.team.constants import EmployeeStatus
from src.features.team.exceptions import (
    EmployeeDismissedError,
    EmployeeNotActiveError,
    EmployeeNotDismissedError,
    EmployeeNotFoundError,
    EmployeeNotPausedError,
)
from src.features.team.schemas import (
    CreateEmployeeRequest,
    DismissEmployeeResponse,
    EmployeeResponse,
    UpdateEmployeeRequest,
)
from src.wallet.client import WalletClient

router = APIRouter(prefix="/team/employees", tags=["Team"])

access_errors = (UnauthorizedError, AccountantOnlyError)


@router.get(
    "",
    response_model=list[EmployeeResponse],
    summary="List employees",
    description=(
        "Accountant only. Sorted by full name, can be filtered by status. Dismissed employees "
        "are included, filter them out with the status for the active team."
    ),
    responses=error_responses(*access_errors),
)
async def list_employees(
    employee_status: EmployeeStatus | None = Query(default=None, alias="status"),
    auth: CurrentAuth = Depends(require_accountant),
    db: AsyncSession = Depends(get_db),
) -> list[EmployeeResponse]:
    employees = await team_service.list_employees(db, auth.company.id, employee_status)
    return [EmployeeResponse.model_validate(employee) for employee in employees]


@router.post(
    "",
    response_model=EmployeeResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Add an employee",
    description=(
        "Accountant only. The employee gets the `invited` status and cannot sign in yet, "
        "the invite link is created separately."
    ),
    responses=error_responses(*access_errors),
)
async def create_employee(
    payload: CreateEmployeeRequest,
    auth: CurrentAuth = Depends(require_accountant),
    db: AsyncSession = Depends(get_db),
) -> EmployeeResponse:
    employee = await team_service.create_employee(db, auth, payload)
    return EmployeeResponse.model_validate(employee)


@router.get(
    "/{employee_id}",
    response_model=EmployeeResponse,
    summary="Get an employee",
    description="Accountant only.",
    responses=error_responses(*access_errors, EmployeeNotFoundError),
)
async def get_employee(
    employee_id: UUID,
    auth: CurrentAuth = Depends(require_accountant),
    db: AsyncSession = Depends(get_db),
) -> EmployeeResponse:
    employee = await team_service.get_employee(db, auth.company.id, employee_id)
    return EmployeeResponse.model_validate(employee)


@router.patch(
    "/{employee_id}",
    response_model=EmployeeResponse,
    summary="Change an employee",
    description=(
        "Accountant only. Missing fields stay unchanged, null clears the nickname or the job "
        "title. The status has its own endpoints."
    ),
    responses=error_responses(*access_errors, EmployeeNotFoundError),
)
async def update_employee(
    employee_id: UUID,
    payload: UpdateEmployeeRequest,
    auth: CurrentAuth = Depends(require_accountant),
    db: AsyncSession = Depends(get_db),
) -> EmployeeResponse:
    employee = await team_service.update_employee(db, auth, employee_id, payload)
    return EmployeeResponse.model_validate(employee)


@router.post(
    "/{employee_id}/pause",
    response_model=EmployeeResponse,
    summary="Stop payouts to an employee",
    description="Accountant only. The employee can still sign in, the others are paid as usual.",
    responses=error_responses(*access_errors, EmployeeNotFoundError, EmployeeNotActiveError),
)
async def pause_employee(
    employee_id: UUID,
    auth: CurrentAuth = Depends(require_accountant),
    db: AsyncSession = Depends(get_db),
) -> EmployeeResponse:
    employee = await team_service.pause_employee(db, auth, employee_id)
    return EmployeeResponse.model_validate(employee)


@router.post(
    "/{employee_id}/resume",
    response_model=EmployeeResponse,
    summary="Allow payouts to an employee again",
    description=(
        "Accountant only. The status becomes `pending_verification` instead of `active` when the "
        "employee has changed the address during the pause and has not confirmed it yet."
    ),
    responses=error_responses(*access_errors, EmployeeNotFoundError, EmployeeNotPausedError),
)
async def resume_employee(
    employee_id: UUID,
    auth: CurrentAuth = Depends(require_accountant),
    db: AsyncSession = Depends(get_db),
) -> EmployeeResponse:
    employee = await team_service.resume_employee(db, auth, employee_id)
    return EmployeeResponse.model_validate(employee)


@router.post(
    "/{employee_id}/dismiss",
    response_model=DismissEmployeeResponse,
    summary="Dismiss an employee into the archive",
    description=(
        "Accountant only, after POST /api/auth/password/confirm. The employee is signed out and "
        "cannot sign in, the invite link and the ZNS name are removed, draft bonuses and every "
        "payout that has not left are cancelled. Payouts already sent are not touched, see "
        "`payouts_in_flight`. The employee is left out of new pay periods. Payouts, payslips, "
        "income statements and the journal stay, so issued statements can still be verified."
    ),
    responses=error_responses(
        *access_errors,
        PasswordConfirmationRequiredError,
        EmployeeNotFoundError,
        EmployeeDismissedError,
    ),
)
async def dismiss_employee(
    employee_id: UUID,
    auth: CurrentAuth = Depends(require_recent_accountant),
    wallet: WalletClient = Depends(get_wallet),
    db: AsyncSession = Depends(get_db),
) -> DismissEmployeeResponse:
    result = await dismissal.dismiss_employee(db, wallet, auth, employee_id)
    return DismissEmployeeResponse(
        employee=EmployeeResponse.model_validate(result.employee),
        cancelled_payouts=result.cancelled_payouts,
        payouts_in_flight=result.payouts_in_flight,
    )


@router.post(
    "/{employee_id}/restore",
    response_model=EmployeeResponse,
    summary="Bring a dismissed employee back",
    description=(
        "Accountant only. The employee can sign in again with the old password and comes back "
        "`paused`, resume the payouts when ready. An employee who never registered comes back "
        "`invited`. Cancelled payouts and bonuses stay cancelled."
    ),
    responses=error_responses(*access_errors, EmployeeNotFoundError, EmployeeNotDismissedError),
)
async def restore_employee(
    employee_id: UUID,
    auth: CurrentAuth = Depends(require_accountant),
    db: AsyncSession = Depends(get_db),
) -> EmployeeResponse:
    employee = await dismissal.restore_employee(db, auth, employee_id)
    return EmployeeResponse.model_validate(employee)
