# SPDX-License-Identifier: AGPL-3.0-or-later
# One-time bonuses, for the accountant only.
from uuid import UUID

from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession

from src.config.database import get_db
from src.dependencies import get_wallet, require_accountant, require_recent_accountant
from src.exceptions import UnauthorizedError, error_responses
from src.features.auth.exceptions import AccountantOnlyError, PasswordConfirmationRequiredError
from src.features.auth.service import CurrentAuth
from src.features.bonuses import service as bonuses_service
from src.features.bonuses.exceptions import (
    BonusNotFoundError,
    BonusNotPayableError,
    BonusStateError,
)
from src.features.bonuses.schemas import BonusPayResponse, BonusResponse, CreateBonusRequest
from src.features.notifications import service as notifications_service
from src.features.notifications.constants import NotificationEvent
from src.features.notifications.service import Notifier, get_notifier
from src.features.payouts.exceptions import EmployeeNotPayableError, PayoutAddressChangedError
from src.features.payouts.schemas import PayoutResponse
from src.features.payroll.exceptions import (
    AmountOutOfRangeError,
    ExchangeRateUnavailableError,
)
from src.features.payroll.rates import ExchangeRateProvider, get_exchange_rate_provider
from src.features.team.exceptions import EmployeeNotFoundError
from src.wallet.client import WalletClient
from src.wallet.exceptions import (
    WalletLockedError,
    WalletNotInitializedError,
    WalletUnavailableError,
)

router = APIRouter(prefix="/bonuses", tags=["Bonuses"])
access_errors = (UnauthorizedError, AccountantOnlyError)


@router.post(
    "",
    response_model=BonusResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create a bonus",
    description="Accountant only. A draft: nothing is converted or sent yet. Amounts are "
    "encrypted at rest.",
    responses=error_responses(*access_errors, EmployeeNotFoundError),
)
async def create_bonus(
    payload: CreateBonusRequest,
    auth: CurrentAuth = Depends(require_accountant),
    db: AsyncSession = Depends(get_db),
) -> BonusResponse:
    return BonusResponse.model_validate(await bonuses_service.create_bonus(db, auth, payload))


@router.get(
    "",
    response_model=list[BonusResponse],
    summary="List bonuses",
    description="Accountant only. Newest first.",
    responses=error_responses(*access_errors),
)
async def list_bonuses(
    auth: CurrentAuth = Depends(require_accountant), db: AsyncSession = Depends(get_db)
) -> list[BonusResponse]:
    bonuses = await bonuses_service.list_bonuses(db, auth.company.id)
    return [BonusResponse.model_validate(bonus) for bonus in bonuses]


@router.post(
    "/{bonus_id}/pay",
    response_model=BonusPayResponse,
    summary="Approve and send a bonus",
    description=(
        "Accountant only, needs a recently confirmed password. The first call converts the "
        "amount at the current rate, freezes it with the verified address and sends one "
        "payout with the idempotency key `bonus:{bonus_id}`. Repeating the call never pays "
        "twice: it asks the wallet about the payout, updates its status and continues it only "
        "while it is pending."
    ),
    responses=error_responses(
        *access_errors,
        PasswordConfirmationRequiredError,
        BonusNotFoundError,
        BonusStateError,
        BonusNotPayableError,
        EmployeeNotPayableError,
        PayoutAddressChangedError,
        ExchangeRateUnavailableError,
        AmountOutOfRangeError,
        WalletNotInitializedError,
        WalletLockedError,
        WalletUnavailableError,
    ),
)
async def pay_bonus(
    bonus_id: UUID,
    auth: CurrentAuth = Depends(require_recent_accountant),
    wallet: WalletClient = Depends(get_wallet),
    rate_provider: ExchangeRateProvider = Depends(get_exchange_rate_provider),
    notifier: Notifier = Depends(get_notifier),
    db: AsyncSession = Depends(get_db),
) -> BonusPayResponse:
    result = await bonuses_service.pay_bonus(db, wallet, rate_provider, auth, bonus_id)
    if result.sent_now:
        await notifications_service.notify(notifier, NotificationEvent.BONUS_SENT)
    return BonusPayResponse(
        bonus=BonusResponse.model_validate(result.bonus),
        payout=PayoutResponse.model_validate(result.payout),
    )


@router.post(
    "/{bonus_id}/cancel",
    response_model=BonusResponse,
    summary="Cancel a draft bonus",
    description="Accountant only. An approved bonus cannot be cancelled: it may be sent already.",
    responses=error_responses(*access_errors, BonusNotFoundError, BonusStateError),
)
async def cancel_bonus(
    bonus_id: UUID,
    auth: CurrentAuth = Depends(require_accountant),
    db: AsyncSession = Depends(get_db),
) -> BonusResponse:
    return BonusResponse.model_validate(await bonuses_service.cancel_bonus(db, auth, bonus_id))
