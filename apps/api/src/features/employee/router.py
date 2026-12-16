# SPDX-License-Identifier: AGPL-3.0-or-later
# Personal cabinet, an employee sees only their own data.
from fastapi import APIRouter, Depends

from src.exceptions import UnauthorizedError, error_responses
from src.features.auth.exceptions import EmployeeOnlyError
from src.features.employee.dependencies import get_current_employee
from src.features.employee.schemas import EmployeeProfileResponse
from src.features.team.exceptions import EmployeeNotFoundError
from src.features.team.models import Employee

router = APIRouter(prefix="/employee", tags=["Employee cabinet"])


@router.get(
    "/me",
    response_model=EmployeeProfileResponse,
    summary="Get my profile",
    description="Employee only. The nickname is a note of the accountant and is not shown.",
    responses=error_responses(UnauthorizedError, EmployeeOnlyError, EmployeeNotFoundError),
)
async def get_my_profile(
    employee: Employee = Depends(get_current_employee),
) -> EmployeeProfileResponse:
    return EmployeeProfileResponse.model_validate(employee)
