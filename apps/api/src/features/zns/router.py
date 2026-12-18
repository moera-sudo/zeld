# SPDX-License-Identifier: AGPL-3.0-or-later
# ZNS names: the employee links a name, the accountant checks all names for changes.
from fastapi import APIRouter, Depends, Response, status
from sqlalchemy.ext.asyncio import AsyncSession

from src.config.database import get_db
from src.dependencies import (
    get_wallet,
    require_accountant,
    require_employee,
    require_recent_password,
)
from src.exceptions import NotFoundError, UnauthorizedError, error_responses
from src.features.auth.exceptions import (
    AccountantOnlyError,
    EmployeeOnlyError,
    PasswordConfirmationRequiredError,
)
from src.features.auth.service import CurrentAuth
from src.features.employee.dependencies import get_current_employee
from src.features.notifications import service as notifications_service
from src.features.notifications.constants import NotificationEvent
from src.features.notifications.service import Notifier, get_notifier
from src.features.team.exceptions import (
    AddressNotShieldedError,
    EmployeeNotFoundError,
    InvalidAddressError,
    TestTransferDelayedError,
    TestTransferFailedError,
    TooManyTransfersError,
    WrongNetworkError,
)
from src.features.team.models import Employee
from src.features.zns import service as zns_service
from src.features.zns.dependencies import get_mock_zns
from src.features.zns.exceptions import (
    InvalidZnsNameError,
    ZnsBindingNotFoundError,
    ZnsNameNotFoundError,
    ZnsUnavailableError,
)
from src.features.zns.resolver import MockZnsResolver, ZnsResolver, get_zns_resolver
from src.features.zns.schemas import (
    CompanyZnsBinding,
    DevZnsRequest,
    LinkZnsRequest,
    LinkZnsResponse,
    ZnsBindingResponse,
    ZnsRefreshResponse,
)
from src.wallet.client import WalletClient
from src.wallet.exceptions import WalletUnavailableError

router = APIRouter(tags=["ZNS names"])
dev_router = APIRouter(prefix="/dev/zns", tags=["Development: mock ZNS"])

employee_errors = (UnauthorizedError, EmployeeOnlyError, EmployeeNotFoundError)
accountant_errors = (UnauthorizedError, AccountantOnlyError)
link_errors = (
    PasswordConfirmationRequiredError,
    ZnsNameNotFoundError,
    ZnsUnavailableError,
    InvalidAddressError,
    WrongNetworkError,
    AddressNotShieldedError,
    TooManyTransfersError,
    TestTransferDelayedError,
    TestTransferFailedError,
    WalletUnavailableError,
)


def _link_response(result: zns_service.LinkResult) -> LinkZnsResponse:
    return LinkZnsResponse(
        **ZnsBindingResponse.model_validate(result.binding).model_dump(),
        test_transfer_sent=result.test_transfer_sent,
    )


@router.get(
    "/employee/zns",
    response_model=ZnsBindingResponse,
    summary="Get my ZNS name",
    description="Employee only. `changed` means payouts are paused until the new address is "
    "confirmed with POST /api/employee/zns/reverify.",
    responses=error_responses(*employee_errors, ZnsBindingNotFoundError),
)
async def get_my_zns(
    employee: Employee = Depends(get_current_employee), db: AsyncSession = Depends(get_db)
) -> ZnsBindingResponse:
    binding = await zns_service.get_synced_binding(db, employee)
    await db.commit()
    return ZnsBindingResponse.model_validate(binding)


@router.put(
    "/employee/zns",
    response_model=LinkZnsResponse,
    summary="Link my ZNS name",
    description=(
        "Employee only, needs a recently typed password. The name is resolved through the ZNS "
        "indexer. Its address must be a testnet Unified Address with an Orchard receiver and is "
        "checked with the usual test transfer: confirm the code at "
        "POST /api/employee/address/confirm. A name that already points to the verified address "
        "becomes active at once."
    ),
    responses=error_responses(*employee_errors, InvalidZnsNameError, *link_errors),
    dependencies=[Depends(require_recent_password)],
)
async def link_my_zns(
    payload: LinkZnsRequest,
    auth: CurrentAuth = Depends(require_employee),
    employee: Employee = Depends(get_current_employee),
    wallet: WalletClient = Depends(get_wallet),
    resolver: ZnsResolver = Depends(get_zns_resolver),
    db: AsyncSession = Depends(get_db),
) -> LinkZnsResponse:
    result = await zns_service.link(db, wallet, resolver, auth, employee.id, payload.name)
    return _link_response(result)


@router.post(
    "/employee/zns/reverify",
    response_model=LinkZnsResponse,
    summary="Confirm the new address of my ZNS name",
    description=(
        "Employee only, needs a recently typed password. Resolves the linked name again and "
        "sends a test transfer to its current address. After the code is confirmed the pause "
        "ends. Payouts of periods approved before still go to the address approved with them."
    ),
    responses=error_responses(*employee_errors, ZnsBindingNotFoundError, *link_errors),
    dependencies=[Depends(require_recent_password)],
)
async def reverify_my_zns(
    auth: CurrentAuth = Depends(require_employee),
    employee: Employee = Depends(get_current_employee),
    wallet: WalletClient = Depends(get_wallet),
    resolver: ZnsResolver = Depends(get_zns_resolver),
    db: AsyncSession = Depends(get_db),
) -> LinkZnsResponse:
    result = await zns_service.link(db, wallet, resolver, auth, employee.id)
    return _link_response(result)


@router.delete(
    "/employee/zns",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Unlink my ZNS name",
    description="Employee only, needs a recently typed password. The payout address stays.",
    responses=error_responses(
        *employee_errors, PasswordConfirmationRequiredError, ZnsBindingNotFoundError
    ),
    dependencies=[Depends(require_recent_password)],
)
async def unlink_my_zns(
    auth: CurrentAuth = Depends(require_employee),
    employee: Employee = Depends(get_current_employee),
    db: AsyncSession = Depends(get_db),
) -> Response:
    await zns_service.unlink(db, auth, employee.id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get(
    "/zns/bindings",
    response_model=list[CompanyZnsBinding],
    summary="List ZNS names of the team",
    description="Accountant only. Addresses are not shown.",
    responses=error_responses(*accountant_errors),
)
async def list_bindings(
    auth: CurrentAuth = Depends(require_accountant), db: AsyncSession = Depends(get_db)
) -> list[CompanyZnsBinding]:
    bindings = await zns_service.list_bindings(db, auth.company.id)
    return [CompanyZnsBinding.model_validate(binding) for binding in bindings]


@router.post(
    "/zns/refresh",
    response_model=ZnsRefreshResponse,
    summary="Check all ZNS names for changes",
    description=(
        "Accountant only. Resolves every linked name. A name with a new address, or without one, "
        "pauses the payouts of its employee until the employee confirms the new address. Names "
        "that cannot be resolved now are left unchanged and counted in `failed`."
    ),
    responses=error_responses(*accountant_errors),
)
async def refresh_bindings(
    auth: CurrentAuth = Depends(require_accountant),
    resolver: ZnsResolver = Depends(get_zns_resolver),
    notifier: Notifier = Depends(get_notifier),
    db: AsyncSession = Depends(get_db),
) -> ZnsRefreshResponse:
    result = await zns_service.refresh_company(db, resolver, auth.company.id)
    if result.changed:
        await notifications_service.notify(
            notifier, NotificationEvent.ZNS_ADDRESS_CHANGED, count=result.changed
        )
    return ZnsRefreshResponse(checked=result.checked, changed=result.changed, failed=result.failed)


@dev_router.put(
    "/{name}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Register or move a name in the mock ZNS",
    responses=error_responses(NotFoundError, InvalidZnsNameError),
)
async def dev_register(
    name: str, payload: DevZnsRequest, resolver: MockZnsResolver = Depends(get_mock_zns)
) -> Response:
    resolver.register(name, payload.address)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@dev_router.delete(
    "/{name}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Release a name in the mock ZNS",
    responses=error_responses(NotFoundError, InvalidZnsNameError),
)
async def dev_release(name: str, resolver: MockZnsResolver = Depends(get_mock_zns)) -> Response:
    resolver.release(name)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
