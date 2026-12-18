# SPDX-License-Identifier: AGPL-3.0-or-later
from uuid import UUID

from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession

from src.config.database import get_db
from src.dependencies import get_wallet, require_accountant, require_recent_accountant
from src.exceptions import UnauthorizedError, error_responses
from src.features.auth.exceptions import AccountantOnlyError, PasswordConfirmationRequiredError
from src.features.auth.service import CurrentAuth
from src.features.notifications import service as notifications_service
from src.features.notifications.constants import NotificationEvent
from src.features.notifications.service import Notifier, get_notifier
from src.features.payouts.constants import PayoutStatus
from src.features.payouts.exceptions import (
    AddressCheckPauseError,
    PayoutPausedError,
    ZnsAddressChangedPauseError,
)
from src.features.payouts.models import Payout
from src.features.payroll import period_service
from src.features.payroll.exceptions import (
    ExchangeRateUnavailableError,
    PayrollPeriodAlreadyExistsError,
    PayrollPeriodHasNoPayeesError,
    PayrollPeriodNotFoundError,
    PayrollPeriodStateError,
    PayrollPreviewUnavailableError,
)
from src.features.payroll.models import PayrollPeriod, PayrollPeriodStatus
from src.features.payroll.period_schemas import (
    PayrollPeriodCreate,
    PayrollPeriodPreview,
    PayrollPeriodProcessResponse,
    PayrollPeriodResponse,
)
from src.features.payroll.rates import ExchangeRateProvider, get_exchange_rate_provider
from src.wallet.client import WalletClient

router = APIRouter(prefix="/payroll/periods", tags=["Payroll periods"])
access_errors = (UnauthorizedError, AccountantOnlyError)
FUNDS_ERRORS = {"insufficient_funds", "funds_pending"}
PAUSE_CODES = {
    error.code for error in (PayoutPausedError, ZnsAddressChangedPauseError, AddressCheckPauseError)
}


@router.post(
    "",
    response_model=PayrollPeriodResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create a draft payroll period",
    responses=error_responses(*access_errors, PayrollPeriodAlreadyExistsError),
)
async def create_period(
    payload: PayrollPeriodCreate,
    auth: CurrentAuth = Depends(require_accountant),
    db: AsyncSession = Depends(get_db),
) -> PayrollPeriodResponse:
    return PayrollPeriodResponse.model_validate(
        await period_service.create_period(db, auth.company.id, payload)
    )


@router.get("", response_model=list[PayrollPeriodResponse], summary="List payroll periods")
async def list_periods(
    auth: CurrentAuth = Depends(require_accountant),
    db: AsyncSession = Depends(get_db),
) -> list[PayrollPeriodResponse]:
    periods = await period_service.list_periods(db, auth.company.id)
    return [PayrollPeriodResponse.model_validate(period) for period in periods]


@router.get(
    "/{period_id}/preview",
    response_model=PayrollPeriodPreview,
    summary="Preview a payroll period",
    description=(
        "Draft previews use live rates and wallet fee estimates; approved previews are frozen."
    ),
    responses=error_responses(
        *access_errors,
        PayrollPeriodNotFoundError,
        ExchangeRateUnavailableError,
        PayrollPreviewUnavailableError,
    ),
)
async def preview_period(
    period_id: UUID,
    auth: CurrentAuth = Depends(require_accountant),
    db: AsyncSession = Depends(get_db),
    wallet: WalletClient = Depends(get_wallet),
    rate_provider: ExchangeRateProvider = Depends(get_exchange_rate_provider),
) -> PayrollPeriodPreview:
    return await period_service.preview_period(
        db, wallet, rate_provider, auth.company.id, period_id
    )


@router.post(
    "/{period_id}/approve",
    response_model=PayrollPeriodPreview,
    summary="Approve and freeze the payroll period",
    description=(
        "Requires a recently confirmed accountant password. This captures each currency rate, "
        "its observation time and source and prepares immutable employee payouts."
    ),
    responses=error_responses(
        *access_errors,
        PasswordConfirmationRequiredError,
        PayrollPeriodNotFoundError,
        PayrollPeriodStateError,
        PayrollPeriodHasNoPayeesError,
        ExchangeRateUnavailableError,
        PayrollPreviewUnavailableError,
    ),
)
async def approve_period(
    period_id: UUID,
    auth: CurrentAuth = Depends(require_recent_accountant),
    db: AsyncSession = Depends(get_db),
    wallet: WalletClient = Depends(get_wallet),
    rate_provider: ExchangeRateProvider = Depends(get_exchange_rate_provider),
    notifier: Notifier = Depends(get_notifier),
) -> PayrollPeriodPreview:
    period, payouts = await period_service.approve_period(
        db, wallet, rate_provider, auth, period_id
    )
    await notifications_service.notify(
        notifier, NotificationEvent.PERIOD_APPROVED, period=_label(period), count=len(payouts)
    )
    return await period_service.preview_period(
        db, wallet, rate_provider, auth.company.id, period.id
    )


@router.post(
    "/{period_id}/process",
    response_model=PayrollPeriodProcessResponse,
    summary="Start or continue a payroll period",
    description="Requires a recently confirmed accountant password. Repeating is idempotent.",
    responses=error_responses(
        *access_errors,
        PasswordConfirmationRequiredError,
        PayrollPeriodNotFoundError,
        PayrollPeriodStateError,
    ),
)
async def process_period(
    period_id: UUID,
    auth: CurrentAuth = Depends(require_recent_accountant),
    db: AsyncSession = Depends(get_db),
    wallet: WalletClient = Depends(get_wallet),
    notifier: Notifier = Depends(get_notifier),
) -> PayrollPeriodProcessResponse:
    before = (await period_service.get_period(db, auth.company.id, period_id)).status
    period, payouts = await period_service.process_period(db, wallet, auth.company.id, period_id)
    await _notify_progress(notifier, before, period, payouts)
    return PayrollPeriodProcessResponse(
        period=PayrollPeriodResponse.model_validate(period), payouts=payouts
    )


def _label(period: PayrollPeriod) -> str:
    return f"{period.period_start.isoformat()}..{period.period_end.isoformat()}"


async def _notify_progress(
    notifier: Notifier, before: PayrollPeriodStatus, period: PayrollPeriod, payouts: list[Payout]
) -> None:
    """Tell the accountant about a finished period or about payouts that wait."""
    label = _label(period)
    if period.status is not before and period.status is PayrollPeriodStatus.COMPLETED:
        await notifications_service.notify(
            notifier, NotificationEvent.PERIOD_COMPLETED, period=label
        )
        return
    if period.status is not before and period.status is PayrollPeriodStatus.PARTIAL:
        await notifications_service.notify(notifier, NotificationEvent.PERIOD_PARTIAL, period=label)
        return
    waiting = [payout for payout in payouts if payout.status is PayoutStatus.PENDING]
    if any(payout.error_code in FUNDS_ERRORS for payout in waiting):
        await notifications_service.notify(
            notifier, NotificationEvent.PERIOD_WAITS_FOR_FUNDS, period=label
        )
    paused = sum(payout.error_code in PAUSE_CODES for payout in waiting)
    if paused:
        await notifications_service.notify(
            notifier, NotificationEvent.PAYOUTS_PAUSED, period=label, count=paused
        )
