# SPDX-License-Identifier: AGPL-3.0-or-later
# Personal cabinet, an employee sees only their own data.
from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession

from src.config.database import get_db
from src.dependencies import get_wallet, require_employee, require_recent_password
from src.exceptions import UnauthorizedError, error_responses, private_validation
from src.features.auth.exceptions import EmployeeOnlyError, PasswordConfirmationRequiredError
from src.features.auth.service import CurrentAuth
from src.features.employee.dependencies import get_current_employee
from src.features.employee.schemas import (
    AddAddressRequest,
    AddressResponse,
    ConfirmAddressRequest,
    EmployeeProfileResponse,
    MyPayoutResponse,
)
from src.features.payouts import service as payouts_service
from src.features.team import address_service
from src.features.team.exceptions import (
    AddressAlreadyVerifiedError,
    AddressNotFoundError,
    AddressNotShieldedError,
    EmployeeNotFoundError,
    InvalidAddressError,
    NoPendingCodeError,
    TestTransferDelayedError,
    TestTransferFailedError,
    TooManyTransfersError,
    WrongCodeError,
    WrongNetworkError,
)
from src.features.team.models import Employee
from src.wallet.client import WalletClient
from src.wallet.exceptions import WalletUnavailableError

router = APIRouter(prefix="/employee", tags=["Employee cabinet"])

access_errors = (UnauthorizedError, EmployeeOnlyError, EmployeeNotFoundError)


@router.get(
    "/me",
    response_model=EmployeeProfileResponse,
    summary="Get my profile",
    description="Employee only. The nickname is a note of the accountant and is not shown.",
    responses=error_responses(*access_errors),
)
async def get_my_profile(
    employee: Employee = Depends(get_current_employee),
) -> EmployeeProfileResponse:
    return EmployeeProfileResponse.model_validate(employee)


@router.get(
    "/payouts",
    response_model=list[MyPayoutResponse],
    summary="List my payouts",
    description="Employee only. Salaries and bonuses of the employee who asks, newest first.",
    responses=error_responses(*access_errors),
)
async def list_my_payouts(
    auth: CurrentAuth = Depends(require_employee),
    employee: Employee = Depends(get_current_employee),
    db: AsyncSession = Depends(get_db),
) -> list[MyPayoutResponse]:
    payouts = await payouts_service.list_payouts(db, auth.company.id, employee_id=employee.id)
    return [MyPayoutResponse.model_validate(payout) for payout in payouts]


@router.get(
    "/address",
    response_model=AddressResponse,
    summary="Get my payout address",
    description="Employee only. Returns the last added address and the state of its check.",
    responses=error_responses(*access_errors, AddressNotFoundError),
)
async def get_my_address(
    employee: Employee = Depends(get_current_employee), db: AsyncSession = Depends(get_db)
) -> AddressResponse:
    address = await address_service.get_last_address(db, employee.id)
    return AddressResponse.model_validate(address)


@router.post(
    "/address",
    response_model=AddressResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Add or change my payout address",
    description=(
        "Employee only, needs a recently typed password. Sends a tiny transfer with a 6-digit "
        "code in the memo. The previous address stops working at once, so payouts wait until the "
        "new one is confirmed. If the transfer does not arrive, repeat the request: it sends a "
        "new code. The number of transfers per day is limited."
    ),
    responses=error_responses(
        *access_errors,
        PasswordConfirmationRequiredError,
        InvalidAddressError,
        WrongNetworkError,
        AddressNotShieldedError,
        AddressAlreadyVerifiedError,
        TooManyTransfersError,
        TestTransferDelayedError,
        TestTransferFailedError,
        WalletUnavailableError,
    ),
    dependencies=[Depends(require_recent_password)],
)
async def add_my_address(
    payload: AddAddressRequest,
    auth: CurrentAuth = Depends(require_employee),
    employee: Employee = Depends(get_current_employee),
    wallet: WalletClient = Depends(get_wallet),
    db: AsyncSession = Depends(get_db),
) -> AddressResponse:
    address = await address_service.request_check(db, wallet, auth, employee.id, payload.address)
    return AddressResponse.model_validate(address)


@router.post(
    "/address/confirm",
    response_model=AddressResponse,
    summary="Confirm my payout address",
    description=(
        "Employee only. Takes the code from the memo of the test transfer. After several wrong "
        "codes the check fails and a new transfer is needed."
    ),
    responses=error_responses(*access_errors, NoPendingCodeError, WrongCodeError),
)
@private_validation(WrongCodeError)
async def confirm_my_address(
    payload: ConfirmAddressRequest,
    auth: CurrentAuth = Depends(require_employee),
    employee: Employee = Depends(get_current_employee),
    db: AsyncSession = Depends(get_db),
) -> AddressResponse:
    address = await address_service.confirm_address(db, auth, employee.id, payload.code)
    return AddressResponse.model_validate(address)
