# SPDX-License-Identifier: AGPL-3.0-or-later
# Payouts of the company, for the accountant only. New payouts are created by the payroll.
from uuid import UUID

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from src.config.database import get_db
from src.dependencies import get_wallet, require_accountant, require_recent_accountant
from src.exceptions import UnauthorizedError, error_responses
from src.features.auth.exceptions import AccountantOnlyError, PasswordConfirmationRequiredError
from src.features.auth.service import CurrentAuth
from src.features.payouts import service as payouts_service
from src.features.payouts.cancellation import cancel_payout
from src.features.payouts.constants import PayoutStatus
from src.features.payouts.exceptions import (
    EmployeeNotPayableError,
    PayoutAddressChangedError,
    PayoutAlreadySentError,
    PayoutInFlightError,
    PayoutNotCancellableError,
    PayoutNotFoundError,
    PayoutOutcomeUnknownError,
)
from src.features.payouts.schemas import PayoutResponse
from src.wallet.client import WalletClient
from src.wallet.exceptions import WalletUnavailableError

router = APIRouter(prefix="/payouts", tags=["Payouts"])

access_errors = (UnauthorizedError, AccountantOnlyError)


@router.get(
    "",
    response_model=list[PayoutResponse],
    summary="List payouts",
    description="Accountant only. Newest first, can be filtered by status and employee.",
    responses=error_responses(*access_errors),
)
async def list_payouts(
    payout_status: PayoutStatus | None = Query(default=None, alias="status"),
    employee_id: UUID | None = Query(default=None),
    auth: CurrentAuth = Depends(require_accountant),
    db: AsyncSession = Depends(get_db),
) -> list[PayoutResponse]:
    payouts = await payouts_service.list_payouts(
        db, auth.company.id, status=payout_status, employee_id=employee_id
    )
    return [PayoutResponse.model_validate(payout) for payout in payouts]


@router.get(
    "/{payout_id}",
    response_model=PayoutResponse,
    summary="Get a payout",
    description="Accountant only.",
    responses=error_responses(*access_errors, PayoutNotFoundError),
)
async def get_payout(
    payout_id: UUID,
    auth: CurrentAuth = Depends(require_accountant),
    db: AsyncSession = Depends(get_db),
) -> PayoutResponse:
    payout = await payouts_service.get_payout(db, auth.company.id, payout_id)
    return PayoutResponse.model_validate(payout)


@router.post(
    "/{payout_id}/retry",
    response_model=PayoutResponse,
    summary="Try to send a payout again",
    description=(
        "Accountant only. It cannot pay twice: first the wallet is asked about the previous "
        "attempt, and a new transaction is created only when that one has never existed or has "
        "expired. A refusal of the wallet is not an HTTP error, see `status` and `error_code`."
    ),
    responses=error_responses(
        *access_errors,
        PayoutNotFoundError,
        PayoutAlreadySentError,
        PayoutOutcomeUnknownError,
        EmployeeNotPayableError,
        PayoutAddressChangedError,
    ),
)
async def retry_payout(
    payout_id: UUID,
    auth: CurrentAuth = Depends(require_accountant),
    wallet: WalletClient = Depends(get_wallet),
    db: AsyncSession = Depends(get_db),
) -> PayoutResponse:
    payout = await payouts_service.retry(db, wallet, auth, payout_id)
    return PayoutResponse.model_validate(payout)


@router.post(
    "/{payout_id}/cancel",
    response_model=PayoutResponse,
    summary="Cancel a payout that has not been sent",
    description=(
        "Accountant only, after POST /api/auth/password/confirm. Allowed for `pending` and "
        "`failed` payouts: the status becomes `cancelled` and the payout is never sent. The queue "
        "of the period goes on without it, and a bonus payout cancels its bonus. A payout the "
        "wallet has already seen is cancelled only when its transaction has expired. The same "
        "salary cannot be paid again in this period, pay the difference as a bonus."
    ),
    responses=error_responses(
        *access_errors,
        PasswordConfirmationRequiredError,
        PayoutNotFoundError,
        PayoutNotCancellableError,
        PayoutInFlightError,
        WalletUnavailableError,
    ),
)
async def cancel(
    payout_id: UUID,
    auth: CurrentAuth = Depends(require_recent_accountant),
    wallet: WalletClient = Depends(get_wallet),
    db: AsyncSession = Depends(get_db),
) -> PayoutResponse:
    payout = await cancel_payout(db, wallet, auth.company.id, payout_id, user_id=auth.user.id)
    return PayoutResponse.model_validate(payout)
