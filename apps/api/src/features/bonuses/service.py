# SPDX-License-Identifier: AGPL-3.0-or-later
# One-time bonuses. Each one becomes at most one payout with the key bonus:{bonus_id}.
import logging
import uuid
from dataclasses import dataclass
from datetime import UTC, datetime

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from src.features.auth.service import CurrentAuth
from src.features.bonuses.constants import WAITS_FOR_SALARIES, BonusStatus
from src.features.bonuses.exceptions import (
    BonusNotFoundError,
    BonusNotPayableError,
    BonusStateError,
)
from src.features.bonuses.models import Bonus
from src.features.bonuses.schemas import CreateBonusRequest
from src.features.journal import service as journal_service
from src.features.payouts import service as payouts_service
from src.features.payouts.constants import PayoutKind, PayoutStatus
from src.features.payouts.exceptions import PayoutPausedError
from src.features.payouts.models import Payout
from src.features.payouts.schemas import PayoutData
from src.features.payroll import period_service
from src.features.payroll.exceptions import (
    ExchangeRateUnavailableError,
    PayrollPreviewUnavailableError,
)
from src.features.payroll.rates import ExchangeRateProvider, RateUnavailableError
from src.features.team import service as team_service
from src.features.team.constants import EmployeeStatus
from src.wallet.client import WalletClient
from src.wallet.constants import MAX_MONEY_ZAT
from src.wallet.exceptions import WalletError

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class PaidBonus:
    bonus: Bonus
    payout: Payout
    # True only when this call has sent the payout
    sent_now: bool


def bonus_memo(bonus_id: uuid.UUID) -> str:
    return f"zeld:bonus:v1:{bonus_id}"


async def create_bonus(db: AsyncSession, auth: CurrentAuth, data: CreateBonusRequest) -> Bonus:
    employee = await team_service.get_employee(db, auth.company.id, data.employee_id)
    bonus = Bonus(
        company_id=auth.company.id,
        employee_id=employee.id,
        amount=data.amount,
        currency=data.currency,
        reason=data.reason or None,
        created_by_user_id=auth.user.id,
    )
    db.add(bonus)
    await db.flush()
    _add_entry(db, bonus, "bonus.created", auth.user.id)
    await db.commit()
    return bonus


async def list_bonuses(db: AsyncSession, company_id: uuid.UUID) -> list[Bonus]:
    result = await db.scalars(
        select(Bonus).where(Bonus.company_id == company_id).order_by(Bonus.created_at.desc())
    )
    return list(result)


async def get_bonus(
    db: AsyncSession, company_id: uuid.UUID, bonus_id: uuid.UUID, *, lock: bool = False
) -> Bonus:
    query = (
        select(Bonus)
        .where(Bonus.id == bonus_id, Bonus.company_id == company_id)
        .execution_options(populate_existing=True)
    )
    bonus = await db.scalar(query.with_for_update() if lock else query)
    if bonus is None:
        raise BonusNotFoundError
    return bonus


async def cancel_bonus(db: AsyncSession, auth: CurrentAuth, bonus_id: uuid.UUID) -> Bonus:
    bonus = await get_bonus(db, auth.company.id, bonus_id, lock=True)
    if bonus.status is not BonusStatus.DRAFT:
        raise BonusStateError
    bonus.status = BonusStatus.CANCELLED
    _add_entry(db, bonus, "bonus.cancelled", auth.user.id)
    await db.commit()
    return bonus


async def pay_bonus(
    db: AsyncSession,
    wallet: WalletClient,
    rate_provider: ExchangeRateProvider,
    auth: CurrentAuth,
    bonus_id: uuid.UUID,
) -> PaidBonus:
    """Freeze the bonus into a payout and send it. Repeating never pays twice. Commits."""
    bonus = await get_bonus(db, auth.company.id, bonus_id, lock=True)
    if bonus.status is BonusStatus.CANCELLED:
        raise BonusStateError
    if bonus.status is BonusStatus.DRAFT:
        await _approve(db, wallet, rate_provider, auth, bonus)
    else:
        # Releases the bonus lock, the payout keeps its own protection
        await db.commit()

    # Only reads the wallet: updates a sent bonus and proves whether a lost one may be resent
    await payouts_service.reconcile(db, wallet, auth.company.id, bonus.payout_id)
    before = await payouts_service.get_payout(db, auth.company.id, bonus.payout_id)
    was_pending = before.status is PayoutStatus.PENDING
    payout = await send_waiting_bonus(db, wallet, auth.company.id, bonus.payout_id)
    return PaidBonus(bonus, payout, sent_now=was_pending and payout.status is PayoutStatus.SENT)


async def send_waiting_bonus(
    db: AsyncSession, wallet: WalletClient, company_id: uuid.UUID, payout_id: uuid.UUID
) -> Payout:
    """Send a pending bonus payout unless salaries wait. The scheduler repeats it. Commits."""
    payout = await payouts_service.get_payout(db, company_id, payout_id)
    if payout.status is not PayoutStatus.PENDING:
        return payout
    # **Important: strict priority, a bonus must not take the money salaries wait for
    if await period_service.salaries_waiting(db, company_id):
        payout = await payouts_service.get_payout(db, company_id, payout_id, lock=True)
        payout.error_code = WAITS_FOR_SALARIES
        await db.commit()
        logger.info("Bonus payout %s waits for the salaries", payout_id)
        return payout
    try:
        return await payouts_service.execute(db, wallet, company_id, payout_id)
    except PayoutPausedError:
        return await payouts_service.get_payout(db, company_id, payout_id)


async def list_waiting_bonus_payouts(db: AsyncSession, company_id: uuid.UUID) -> list[uuid.UUID]:
    """Approved bonuses whose payout is still pending, oldest first."""
    result = await db.scalars(
        select(Payout.id)
        .join(Bonus, Bonus.payout_id == Payout.id)
        .where(Bonus.company_id == company_id, Payout.status == PayoutStatus.PENDING)
        .order_by(Bonus.approved_at, Payout.id)
    )
    return list(result)


async def _approve(
    db: AsyncSession,
    wallet: WalletClient,
    rate_provider: ExchangeRateProvider,
    auth: CurrentAuth,
    bonus: Bonus,
) -> None:
    employee = await team_service.get_employee(db, auth.company.id, bonus.employee_id)
    verified = await team_service.get_verified_address(db, employee.id)
    if employee.status is not EmployeeStatus.ACTIVE or verified is None:
        raise BonusNotPayableError
    account_id = auth.company.wallet_account_id
    if not account_id:
        raise PayrollPreviewUnavailableError("Company wallet is not initialized")
    try:
        quotes = await rate_provider.get_rates({bonus.currency})
        quote = period_service.validate_quote(quotes[bonus.currency])
    except (RateUnavailableError, KeyError, ValueError) as exc:
        raise ExchangeRateUnavailableError from exc
    amount_zat = period_service.fiat_to_zatoshi(bonus.amount, quote)
    try:
        fee_zat = await wallet.estimate_fee(account_id, verified.address, amount_zat)
    except WalletError as exc:
        raise PayrollPreviewUnavailableError from exc
    if fee_zat < 0 or fee_zat > MAX_MONEY_ZAT:
        raise PayrollPreviewUnavailableError("Wallet returned an invalid fee")

    payout = await payouts_service.prepare(
        db,
        auth.company.id,
        PayoutData(
            employee_id=employee.id,
            kind=PayoutKind.BONUS,
            source_id=bonus.id,
            amount_zat=amount_zat,
            fiat_amount=bonus.amount,
            currency=bonus.currency,
            rate=quote.fiat_per_zec,
            memo=bonus_memo(bonus.id),
            rate_observed_at=quote.observed_at,
            rate_source=quote.source,
            network_fee_zat=fee_zat,
            address=verified.address,
        ),
    )
    bonus.status = BonusStatus.APPROVED
    bonus.approved_by_user_id = auth.user.id
    bonus.approved_at = datetime.now(UTC)
    bonus.payout_id = payout.id
    _add_entry(db, bonus, "bonus.approved", auth.user.id)
    await db.commit()
    logger.info("Bonus %s approved as payout %s", bonus.id, payout.id)


def _add_entry(db: AsyncSession, bonus: Bonus, action: str, user_id: uuid.UUID) -> None:
    journal_service.add_entry(
        db, bonus.company_id, action, user_id=user_id, entity="bonus", entity_id=bonus.id
    )
