# SPDX-License-Identifier: AGPL-3.0-or-later
# Sending payouts without paying twice. The queue decides whom to pay and calls these functions.
import logging
import uuid
from datetime import UTC, datetime, timedelta

from sqlalchemy import or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from src.features.auth.service import CurrentAuth
from src.features.journal import service as journal_service
from src.features.payouts.config import payout_settings
from src.features.payouts.constants import CancelReason, PayoutStatus
from src.features.payouts.exceptions import (
    AddressCheckPauseError,
    EmployeeNotPayableError,
    PayoutAddressChangedError,
    PayoutAlreadySentError,
    PayoutFrozenError,
    PayoutInFlightError,
    PayoutNotCancellableError,
    PayoutNotFoundError,
    PayoutOutcomeUnknownError,
    PayoutPausedError,
    ZnsAddressChangedPauseError,
)
from src.features.payouts.models import Payout
from src.features.payouts.schemas import PayoutData
from src.features.payroll.models import PayrollPeriod, PayrollPeriodStatus
from src.features.team import service as team_service
from src.features.team.constants import EmployeeStatus
from src.features.team.models import Company, Employee
from src.features.zns import service as zns_service
from src.wallet.client import WalletClient
from src.wallet.constants import SendState
from src.wallet.exceptions import (
    AccountNotFoundError,
    IdempotencyConflictError,
    InvalidRecipientError,
    WalletError,
)
from src.wallet.schemas import SendRequest, SendResult

logger = logging.getLogger(__name__)

# Trying again will not help. Other refusals are temporary: no money, a locked wallet and so on
PERMANENT_ERRORS = (InvalidRecipientError, AccountNotFoundError, IdempotencyConflictError)
CAN_BE_SENT = (PayoutStatus.PENDING, PayoutStatus.FAILED)
# The same set: no money has left, as far as the wallet knows
CAN_BE_CANCELLED = CAN_BE_SENT
# The money may be gone, but the balance does not show it yet
RESERVED = (PayoutStatus.SENDING, PayoutStatus.UNKNOWN)


async def list_payouts(
    db: AsyncSession,
    company_id: uuid.UUID,
    *,
    status: PayoutStatus | None = None,
    employee_id: uuid.UUID | None = None,
) -> list[Payout]:
    query = select(Payout).where(Payout.company_id == company_id)
    if status:
        query = query.where(Payout.status == status)
    if employee_id:
        query = query.where(Payout.employee_id == employee_id)
    return list(await db.scalars(query.order_by(Payout.created_at.desc())))


async def get_payout(
    db: AsyncSession, company_id: uuid.UUID, payout_id: uuid.UUID, *, lock: bool = False
) -> Payout:
    # The payout may be already loaded, always read its current state
    query = (
        select(Payout)
        .where(Payout.id == payout_id, Payout.company_id == company_id)
        .execution_options(populate_existing=True)
    )
    payout = await db.scalar(query.with_for_update() if lock else query)
    if payout is None:
        raise PayoutNotFoundError
    return payout


async def prepare(db: AsyncSession, company_id: uuid.UUID, data: PayoutData) -> Payout:
    """Create a payout, or update it while nothing could have been sent. Does not commit.

    One period gives one payout per employee, so a repeated call returns the same payout.
    """
    # The employee is always locked before the payout, otherwise two requests may block each other
    employee = await team_service.get_employee(db, company_id, data.employee_id, lock=True)
    values = {
        "amount_zat": data.amount_zat,
        "fiat_amount": data.fiat_amount,
        "currency": data.currency,
        "rate": data.rate,
        "rate_observed_at": data.rate_observed_at,
        "rate_source": data.rate_source,
        "network_fee_zat": data.network_fee_zat,
        "period_id": data.period_id,
        "memo": data.memo,
        "priority": data.priority,
    }
    if data.address is not None:
        values["address"] = data.address
        values["address_from_approval"] = True
    payout = await db.scalar(
        select(Payout)
        .where(Payout.idempotency_key == data.idempotency_key)
        .with_for_update()
        .execution_options(populate_existing=True)
    )
    if payout is None:
        payout = Payout(
            company_id=company_id,
            employee_id=employee.id,
            kind=data.kind,
            idempotency_key=data.idempotency_key,
            **values,
        )
        db.add(payout)
        await db.flush()
        _add_journal_entry(db, payout, "payout.prepared")
        return payout

    if payout.employee_id != employee.id:
        raise PayoutFrozenError
    if all(getattr(payout, field) == value for field, value in values.items()):
        return payout
    if payout.period_id is not None:
        period_status = await db.scalar(
            select(PayrollPeriod.status).where(PayrollPeriod.id == payout.period_id)
        )
        if period_status is not PayrollPeriodStatus.DRAFT:
            raise PayoutFrozenError
    if payout.is_frozen or payout.status not in CAN_BE_SENT:
        raise PayoutFrozenError
    for field, value in values.items():
        setattr(payout, field, value)
    payout.status = PayoutStatus.PENDING
    payout.error_code = None
    await db.flush()
    return payout


async def execute(
    db: AsyncSession, wallet: WalletClient, company_id: uuid.UUID, payout_id: uuid.UUID
) -> Payout:
    """Send a payout. Commits. A payout that is already being sent is returned unchanged.

    Wallet errors are not raised: look at `status` and `error_code` of the returned payout.
    """
    company = await db.get_one(Company, company_id)
    request = await _start_sending(db, company_id, payout_id)
    if request is None:
        return await get_payout(db, company_id, payout_id)

    # No database transaction is open here, the wallet may need a lot of time
    result: SendResult | None = None
    error: WalletError | None = None
    try:
        result = await wallet.send(company.wallet_account_id or "", request)
    except WalletError as exc:
        error = exc

    payout = await get_payout(db, company_id, payout_id, lock=True)
    if result:
        _apply_result(db, payout, result)
    elif error and payout.status is PayoutStatus.SENDING:
        _apply_error(payout, error)
    await db.commit()
    return payout


async def reconcile(
    db: AsyncSession,
    wallet: WalletClient,
    company_id: uuid.UUID,
    payout_id: uuid.UUID | None = None,
) -> None:
    """Ask the wallet about every unfinished payout, or about one of them. Commits.

    Call it regularly and before sending new payouts: it only reads and never sends money.
    """
    interrupted_after = timedelta(seconds=payout_settings.payout_interrupted_after_seconds)
    query = select(Payout.id).where(
        Payout.company_id == company_id,
        or_(
            Payout.status.in_([PayoutStatus.UNKNOWN, PayoutStatus.SENT]),
            (Payout.status == PayoutStatus.SENDING)
            & (Payout.started_at < datetime.now(UTC) - interrupted_after),
        ),
    )
    if payout_id:
        query = query.where(Payout.id == payout_id)

    for unfinished_id in list(await db.scalars(query)):
        payout = await get_payout(db, company_id, unfinished_id)
        checked_status = payout.status
        try:
            result = await wallet.get_send_by_key(payout.idempotency_key)
        except WalletError as exc:
            # The wallet is down or busy, the next call will continue
            logger.warning("Payouts were not checked: %s", exc.code)
            return
        payout = await get_payout(db, company_id, unfinished_id, lock=True)
        if payout.status is not checked_status:
            logger.info("Payout %s was updated by another request", unfinished_id)
        elif result:
            _apply_result(db, payout, result)
        else:
            _apply_missing_record(payout)
        await db.commit()


async def retry(
    db: AsyncSession, wallet: WalletClient, auth: CurrentAuth, payout_id: uuid.UUID
) -> Payout:
    """The button of the accountant. It obeys the same rules as the automatic sending."""
    await reconcile(db, wallet, auth.company.id, payout_id)
    payout = await get_payout(db, auth.company.id, payout_id)
    if payout.status in (PayoutStatus.SENT, PayoutStatus.CONFIRMED):
        raise PayoutAlreadySentError
    if payout.status not in CAN_BE_SENT:
        raise PayoutOutcomeUnknownError
    _add_journal_entry(db, payout, "payout.retried", auth.user.id)
    return await execute(db, wallet, auth.company.id, payout_id)


async def cancel(
    db: AsyncSession,
    wallet: WalletClient,
    company_id: uuid.UUID,
    payout_id: uuid.UUID,
    *,
    user_id: uuid.UUID | None,
    reason: CancelReason = CancelReason.BY_ACCOUNTANT,
) -> Payout:
    """Stop a payout that has not left. Commits. The idempotency key stays taken for good."""
    payout = await get_payout(db, company_id, payout_id)
    if payout.status not in CAN_BE_CANCELLED:
        raise PayoutNotCancellableError
    if payout.is_frozen:
        # !Critically dangerous: the wallet may have seen it, cancel only what can never be mined
        result = await wallet.get_send_by_key(payout.idempotency_key)
        if result is not None and result.state is not SendState.EXPIRED:
            raise PayoutInFlightError

    payout = await get_payout(db, company_id, payout_id, lock=True)
    # The scheduler may have started sending while the wallet was asked
    if payout.status not in CAN_BE_CANCELLED:
        raise PayoutNotCancellableError
    payout.status = PayoutStatus.CANCELLED
    payout.error_code = reason
    _add_journal_entry(db, payout, "payout.cancelled", user_id)
    await db.commit()
    logger.info("Payout %s cancelled: %s", payout.id, reason)
    return payout


async def list_cancellable_ids(
    db: AsyncSession, company_id: uuid.UUID, employee_id: uuid.UUID
) -> list[uuid.UUID]:
    """Payouts of the employee that have not left yet."""
    ids = await db.scalars(
        select(Payout.id).where(
            Payout.company_id == company_id,
            Payout.employee_id == employee_id,
            Payout.status.in_(CAN_BE_CANCELLED),
        )
    )
    return list(ids)


async def count_in_flight(db: AsyncSession, company_id: uuid.UUID, employee_id: uuid.UUID) -> int:
    """Payouts of the employee that may have left already."""
    ids = await db.scalars(
        select(Payout.id).where(
            Payout.company_id == company_id,
            Payout.employee_id == employee_id,
            Payout.status.in_([PayoutStatus.SENDING, PayoutStatus.UNKNOWN, PayoutStatus.SENT]),
        )
    )
    return len(list(ids))


async def get_reserved_amount(db: AsyncSession, company_id: uuid.UUID) -> int:
    """Zatoshi of payouts with an unknown outcome. Subtract it from the spendable balance."""
    amounts = await db.scalars(
        select(Payout.amount_zat).where(
            Payout.company_id == company_id, Payout.status.in_(RESERVED)
        )
    )
    return sum(amounts)


async def _start_sending(
    db: AsyncSession, company_id: uuid.UUID, payout_id: uuid.UUID
) -> SendRequest | None:
    """Save `sending` before the wallet is called, so a crash cannot hide a payment."""
    payout = await get_payout(db, company_id, payout_id)
    employee = await team_service.get_employee(db, company_id, payout.employee_id, lock=True)
    payout = await get_payout(db, company_id, payout_id, lock=True)
    if payout.status not in CAN_BE_SENT:
        # Another worker has been faster, only release the locks
        await db.commit()
        return None

    try:
        recipient = await _resolve_recipient(db, payout, employee)
    except PayoutPausedError as exc:
        # The payout waits for the employee, the queue goes on with the others
        payout.error_code = exc.code
        await db.commit()
        raise

    request = SendRequest(
        to=recipient,
        amount_zat=payout.amount_zat,
        memo=payout.memo,
        idempotency_key=payout.idempotency_key,
    )
    payout.address = recipient
    payout.status = PayoutStatus.SENDING
    payout.error_code = None
    payout.started_at = datetime.now(UTC)
    await db.commit()
    return request


async def _resolve_recipient(db: AsyncSession, payout: Payout, employee: Employee) -> str:
    """The address to pay. Raises PayoutPausedError while the payout has to wait."""
    if employee.status in (EmployeeStatus.INVITED, EmployeeStatus.PAUSED, EmployeeStatus.DISMISSED):
        raise EmployeeNotPayableError
    # **Important: a new ZNS address is not trusted until the employee proves it
    if await zns_service.is_payout_paused(db, employee.id):
        raise ZnsAddressChangedPauseError
    verified = await team_service.get_verified_address(db, employee.id)
    payable = employee.status is EmployeeStatus.ACTIVE and verified is not None
    if payout.address_from_approval and payout.address:
        # The approved address is final: a new binding does not redirect an approved payout
        if not payable:
            raise AddressCheckPauseError
        return payout.address
    if not payable or verified is None:
        raise EmployeeNotPayableError
    if payout.is_frozen and payout.address != verified.address:
        raise PayoutAddressChangedError
    return verified.address


def _apply_result(db: AsyncSession, payout: Payout, result: SendResult) -> None:
    """Copy the state of the transaction from the wallet."""
    if payout.status is PayoutStatus.CONFIRMED or result.attempt < payout.attempt:
        return
    payout.is_frozen = True
    payout.txid = result.txid
    payout.attempt = result.attempt
    payout.error_code = None

    if result.state is SendState.CREATING:
        payout.status = PayoutStatus.UNKNOWN
        return
    if result.state is SendState.EXPIRED:
        # **Important: only the wallet can prove it. The same key gives a new transaction
        payout.status = PayoutStatus.PENDING
        payout.error_code = "transaction_expired"
        payout.sent_at = None
        logger.warning("Payout %s has expired and can be sent again", payout.id)
        return

    payout.status = PayoutStatus.SENT
    if payout.sent_at is None:
        payout.sent_at = datetime.now(UTC)
        _add_journal_entry(db, payout, "payout.sent")
    if result.confirmations >= payout_settings.payout_confirmations:
        payout.status = PayoutStatus.CONFIRMED
        payout.confirmed_at = datetime.now(UTC)
        _add_journal_entry(db, payout, "payout.confirmed")


def _apply_error(payout: Payout, error: WalletError) -> None:
    payout.error_code = error.code
    if error.outcome_unknown:
        payout.status = PayoutStatus.UNKNOWN
        payout.is_frozen = True
    elif isinstance(error, PERMANENT_ERRORS):
        payout.status = PayoutStatus.FAILED
    else:
        payout.status = PayoutStatus.PENDING
    logger.warning("Payout %s is %s: %s", payout.id, payout.status, error.code)


def _apply_missing_record(payout: Payout) -> None:
    """The wallet does not know the payout."""
    if payout.txid:
        # !Critically dangerous: the transaction existed, so the wallet has lost its records
        payout.status = PayoutStatus.UNKNOWN
        payout.error_code = "wallet_record_missing"
        logger.critical("The wallet has no record of the sent payout %s", payout.id)
        return
    # The request never reached the wallet. The data stays frozen in case it arrives late
    payout.status = PayoutStatus.PENDING
    payout.is_frozen = True


def _add_journal_entry(
    db: AsyncSession, payout: Payout, action: str, user_id: uuid.UUID | None = None
) -> None:
    journal_service.add_entry(
        db, payout.company_id, action, user_id=user_id, entity="payout", entity_id=payout.id
    )
