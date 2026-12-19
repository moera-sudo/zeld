# SPDX-License-Identifier: AGPL-3.0-or-later
# Build, approve and execute immutable payroll periods, strictly in the order of priority.

import logging
import uuid
from dataclasses import dataclass
from datetime import UTC, date, datetime, time, timedelta
from decimal import ROUND_HALF_UP, Decimal
from zoneinfo import ZoneInfo

from sqlalchemy import and_, or_, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from src.features.auth.service import CurrentAuth
from src.features.journal import service as journal_service
from src.features.notifications import service as notifications_service
from src.features.notifications.constants import NotificationEvent
from src.features.notifications.service import Notifier
from src.features.payouts import service as payouts_service
from src.features.payouts.constants import PayoutKind, PayoutStatus
from src.features.payouts.exceptions import (
    AddressCheckPauseError,
    EmployeeNotPayableError,
    PayoutAddressChangedError,
    PayoutPausedError,
    ZnsAddressChangedPauseError,
)
from src.features.payouts.models import Payout
from src.features.payouts.problems import describe
from src.features.payouts.schemas import PayoutData
from src.features.payroll.config import payroll_settings
from src.features.payroll.exceptions import (
    AmountOutOfRangeError,
    ExchangeRateUnavailableError,
    PayrollPeriodAlreadyExistsError,
    PayrollPeriodHasNoPayeesError,
    PayrollPeriodNotFoundError,
    PayrollPeriodStateError,
)
from src.features.payroll.models import (
    PayrollPeriod,
    PayrollPeriodRate,
    PayrollPeriodStatus,
    SalarySetting,
)
from src.features.payroll.payslip import PayslipDocument, build_payslip_proof, payslip_id_for
from src.features.payroll.period_schemas import (
    PayrollPeriodCreate,
    PayrollPeriodPreview,
    PayrollPeriodPreviewLine,
    PayrollPeriodResponse,
    PeriodProgress,
)
from src.features.payroll.rates import ExchangeRateProvider, RateQuote, RateUnavailableError
from src.features.team.constants import AddressStatus, Currency, EmployeeStatus
from src.features.team.models import Company, Employee, EmployeeAddress
from src.problems import Problem, Resolution
from src.wallet.client import WalletClient
from src.wallet.constants import MAX_MONEY_ZAT
from src.wallet.exceptions import WalletNotInitializedError, WalletProtocolError

logger = logging.getLogger(__name__)

ZATOSHI_PER_ZEC = Decimal(100_000_000)
# The wallet answers with these when the company account cannot pay right now
FUNDS_ERROR_CODES = ("insufficient_funds", "funds_pending")
ACTIVE_PERIOD_STATUSES = (PayrollPeriodStatus.APPROVED, PayrollPeriodStatus.PROCESSING)
FINISHED_OR_ACTIVE_STATUSES = (
    PayrollPeriodStatus.PROCESSING,
    PayrollPeriodStatus.PARTIAL,
    PayrollPeriodStatus.COMPLETED,
)
FINAL_PAYOUT_STATUSES = {PayoutStatus.CONFIRMED, PayoutStatus.FAILED, PayoutStatus.CANCELLED}
IN_FLIGHT_STATUSES = (PayoutStatus.SENDING, PayoutStatus.SENT, PayoutStatus.UNKNOWN)
PAUSE_CODES = {
    error.code for error in (PayoutPausedError, ZnsAddressChangedPauseError, AddressCheckPauseError)
}


@dataclass(frozen=True)
class _CalculatedLine:
    line: PayrollPeriodPreviewLine
    employee_id: uuid.UUID
    currency: Currency | None
    rate_quote: RateQuote | None
    payout_data: PayoutData | None


async def create_period(
    db: AsyncSession, company_id: uuid.UUID, data: PayrollPeriodCreate
) -> PayrollPeriod:
    period = PayrollPeriod(
        company_id=company_id,
        period_start=data.period_start,
        period_end=data.period_end,
    )
    db.add(period)
    try:
        await db.flush()
    except IntegrityError as exc:
        await db.rollback()
        raise PayrollPeriodAlreadyExistsError from exc
    journal_service.add_entry(
        db,
        company_id,
        "payroll_period.created",
        entity="payroll_period",
        entity_id=period.id,
    )
    await db.commit()
    return period


async def list_periods(db: AsyncSession, company_id: uuid.UUID) -> list[PayrollPeriod]:
    result = await db.scalars(
        select(PayrollPeriod)
        .where(PayrollPeriod.company_id == company_id)
        .order_by(PayrollPeriod.period_start.desc(), PayrollPeriod.id.desc())
    )
    return list(result)


async def get_period(
    db: AsyncSession, company_id: uuid.UUID, period_id: uuid.UUID, *, lock: bool = False
) -> PayrollPeriod:
    query = (
        select(PayrollPeriod)
        .where(PayrollPeriod.id == period_id, PayrollPeriod.company_id == company_id)
        .execution_options(populate_existing=True)
    )
    period = await db.scalar(query.with_for_update() if lock else query)
    if period is None:
        raise PayrollPeriodNotFoundError
    return period


async def preview_period(
    db: AsyncSession,
    wallet: WalletClient,
    rate_provider: ExchangeRateProvider,
    company_id: uuid.UUID,
    period_id: uuid.UUID,
) -> PayrollPeriodPreview:
    period = await get_period(db, company_id, period_id)
    if period.status is not PayrollPeriodStatus.DRAFT:
        return await _approved_preview(db, period)
    lines = await _calculate_lines(db, wallet, rate_provider, period, persist=False)
    return _make_preview(await describe_period(db, period), [result.line for result in lines])


async def approve_period(
    db: AsyncSession,
    wallet: WalletClient,
    rate_provider: ExchangeRateProvider,
    auth: CurrentAuth,
    period_id: uuid.UUID,
) -> tuple[PayrollPeriod, list[Payout]]:
    period = await get_period(db, auth.company.id, period_id, lock=True)
    if period.status is not PayrollPeriodStatus.DRAFT:
        raise PayrollPeriodStateError
    calculated = await _calculate_lines(
        db, wallet, rate_provider, period, persist=True, require_payees=True
    )
    now = datetime.now(UTC)
    quote_by_currency: dict[Currency, RateQuote] = {}
    payouts: list[Payout] = []
    for item in calculated:
        if item.rate_quote is not None and item.currency is not None:
            quote_by_currency[item.currency] = item.rate_quote
        if item.payout_data is not None:
            payouts.append(await payouts_service.prepare(db, auth.company.id, item.payout_data))
    period.excluded_payee_count = sum(
        item.line.fiat_amount is not None and not item.line.payable for item in calculated
    )
    for currency, quote in quote_by_currency.items():
        db.add(
            PayrollPeriodRate(
                period_id=period.id,
                currency=currency,
                fiat_per_zec=quote.fiat_per_zec,
                observed_at=quote.observed_at,
                source=quote.source,
            )
        )
    period.status = PayrollPeriodStatus.APPROVED
    period.approved_by_user_id = auth.user.id
    period.approved_at = now
    journal_service.add_entry(
        db,
        auth.company.id,
        "payroll_period.approved",
        user_id=auth.user.id,
        entity="payroll_period",
        entity_id=period.id,
    )
    await db.commit()
    return period, payouts


async def process_period(
    db: AsyncSession, wallet: WalletClient, company_id: uuid.UUID, period_id: uuid.UUID
) -> tuple[PayrollPeriod, list[Payout]]:
    """Start or continue the payouts of an approved period. Repeating is safe. Commits."""
    period = await _start_processing(db, company_id, period_id)
    if period.status is not PayrollPeriodStatus.COMPLETED:
        await _reconcile_in_flight(db, wallet, company_id, period.id)
        await _send_in_priority_order(db, wallet, company_id, period.id)
        period = await _update_period_status(db, company_id, period.id)
    return period, await _period_payouts(db, period.id)


async def salaries_waiting(db: AsyncSession, company_id: uuid.UUID) -> bool:
    """True while salaries of a due period wait to be sent or wait for funds.

    Payouts paused because of one employee do not count: they must not hold the others. An
    approved period that waits for its payout day does not hold bonuses either.
    """
    periods = await db.scalars(
        select(PayrollPeriod)
        .join(Payout, Payout.period_id == PayrollPeriod.id)
        .where(
            PayrollPeriod.company_id == company_id,
            PayrollPeriod.status.in_(ACTIVE_PERIOD_STATUSES),
            Payout.status == PayoutStatus.PENDING,
            or_(Payout.error_code.is_(None), Payout.error_code.in_(FUNDS_ERROR_CODES)),
        )
        .distinct()
    )
    company = await db.get_one(Company, company_id)
    return any(_is_due(period, company) for period in periods)


def _is_due(period: PayrollPeriod, company: Company) -> bool:
    return period.status is PayrollPeriodStatus.PROCESSING or payout_starts_at(
        period, company
    ) <= datetime.now(UTC)


async def _start_processing(
    db: AsyncSession, company_id: uuid.UUID, period_id: uuid.UUID
) -> PayrollPeriod:
    period = await get_period(db, company_id, period_id, lock=True)
    if period.status is PayrollPeriodStatus.APPROVED:
        period.status = PayrollPeriodStatus.PROCESSING
        period.processing_started_at = datetime.now(UTC)
        _add_period_entry(db, period, "payroll_period.processing")
        await db.commit()
    elif period.status not in FINISHED_OR_ACTIVE_STATUSES:
        raise PayrollPeriodStateError
    else:
        # Releases the lock, every payout has its own
        await db.commit()
    return period


async def _reconcile_in_flight(
    db: AsyncSession, wallet: WalletClient, company_id: uuid.UUID, period_id: uuid.UUID
) -> None:
    """Ask the wallet about every sent payout first, so the queue sees their real state."""
    for payout in await _period_payouts(db, period_id):
        if payout.status in IN_FLIGHT_STATUSES:
            await payouts_service.reconcile(db, wallet, company_id, payout.id)


async def _send_in_priority_order(
    db: AsyncSession, wallet: WalletClient, company_id: uuid.UUID, period_id: uuid.UUID
) -> None:
    for payout in await _period_payouts(db, period_id):
        if payout.status is not PayoutStatus.PENDING:
            continue
        try:
            sent = await payouts_service.execute(db, wallet, company_id, payout.id)
        except PayoutPausedError:
            # Waits with the reason in error_code and is sent once the employee is ready
            continue
        except (EmployeeNotPayableError, PayoutAddressChangedError) as exc:
            await _fail_payout(db, company_id, payout.id, exc.code)
            continue
        if sent.status is PayoutStatus.PENDING and sent.error_code:
            # **Important: strict priority, lower payouts must not take the money of this one.
            # The other reasons (locked or busy wallet) stop all of them anyway
            logger.info("Payroll period %s waits: %s", period_id, sent.error_code)
            break


async def _fail_payout(
    db: AsyncSession, company_id: uuid.UUID, payout_id: uuid.UUID, error_code: str
) -> None:
    payout = await payouts_service.get_payout(db, company_id, payout_id, lock=True)
    payout.status = PayoutStatus.FAILED
    payout.error_code = error_code
    await db.commit()
    logger.warning("Payout %s failed: %s", payout_id, error_code)


async def refresh_period_status(
    db: AsyncSession, company_id: uuid.UUID, period_id: uuid.UUID
) -> PayrollPeriod:
    """Finish a started period whose payouts are all final, e.g. after a cancellation. Commits."""
    period = await get_period(db, company_id, period_id)
    if period.status not in (PayrollPeriodStatus.PROCESSING, PayrollPeriodStatus.PARTIAL):
        return period
    return await _update_period_status(db, company_id, period_id)


async def _update_period_status(
    db: AsyncSession, company_id: uuid.UUID, period_id: uuid.UUID
) -> PayrollPeriod:
    statuses = {payout.status for payout in await _period_payouts(db, period_id)}
    period = await get_period(db, company_id, period_id, lock=True)
    all_paid = statuses == {PayoutStatus.CONFIRMED} and period.excluded_payee_count == 0
    all_final = bool(statuses) and statuses <= FINAL_PAYOUT_STATUSES
    if all_paid and period.status is not PayrollPeriodStatus.COMPLETED:
        period.status = PayrollPeriodStatus.COMPLETED
        period.completed_at = datetime.now(UTC)
        _add_period_entry(db, period, "payroll_period.completed")
    elif not all_paid and all_final and period.status is not PayrollPeriodStatus.PARTIAL:
        period.status = PayrollPeriodStatus.PARTIAL
        period.completed_at = datetime.now(UTC)
        _add_period_entry(db, period, "payroll_period.partial")
    await db.commit()
    return period


def _add_period_entry(db: AsyncSession, period: PayrollPeriod, action: str) -> None:
    journal_service.add_entry(
        db, period.company_id, action, entity="payroll_period", entity_id=period.id
    )


async def list_due_period_ids(db: AsyncSession, company: Company) -> list[uuid.UUID]:
    """Periods the scheduler pays now, in the order of approval.

    A period being paid always continues. An approved one waits for the payout day of the
    company, the accountant may start it earlier with the process endpoint.
    """
    result = await db.scalars(
        select(PayrollPeriod)
        .where(
            PayrollPeriod.company_id == company.id,
            PayrollPeriod.status.in_(ACTIVE_PERIOD_STATUSES),
        )
        .order_by(PayrollPeriod.approved_at, PayrollPeriod.id)
    )
    return [period.id for period in result if _is_due(period, company)]


def payout_starts_at(period: PayrollPeriod, company: Company) -> datetime:
    """The first payout day of the company on or after the last day of the period, local hour."""
    day = _payout_day_on_or_after(period.period_end, company.payout_day)
    local = datetime.combine(day, time(payroll_settings.payout_start_hour))
    return local.replace(tzinfo=ZoneInfo(company.timezone)).astimezone(UTC)


def _payout_day_on_or_after(start: date, payout_day: int) -> date:
    # payout_day is 1..28, so every month has it
    candidate = start.replace(day=payout_day)
    if candidate >= start:
        return candidate
    next_month = start.replace(day=28) + timedelta(days=4)
    return next_month.replace(day=payout_day)


def period_label(period: PayrollPeriod) -> str:
    return f"{period.period_start.isoformat()}..{period.period_end.isoformat()}"


async def notify_progress(
    notifier: Notifier, before: PayrollPeriodStatus, period: PayrollPeriod, payouts: list[Payout]
) -> None:
    """Tell the accountant about a finished period or about payouts that wait."""
    label = period_label(period)
    if period.status is not before and period.status is PayrollPeriodStatus.COMPLETED:
        await notifications_service.notify(
            notifier, NotificationEvent.PERIOD_COMPLETED, period=label
        )
        return
    if period.status is not before and period.status is PayrollPeriodStatus.PARTIAL:
        await notifications_service.notify(notifier, NotificationEvent.PERIOD_PARTIAL, period=label)
        return
    waiting = [payout for payout in payouts if payout.status is PayoutStatus.PENDING]
    if any(payout.error_code in FUNDS_ERROR_CODES for payout in waiting):
        await notifications_service.notify(
            notifier, NotificationEvent.PERIOD_WAITS_FOR_FUNDS, period=label
        )
    paused = sum(payout.error_code in PAUSE_CODES for payout in waiting)
    if paused:
        await notifications_service.notify(
            notifier, NotificationEvent.PAYOUTS_PAUSED, period=label, count=paused
        )


async def describe_periods(
    db: AsyncSession, periods: list[PayrollPeriod]
) -> list[PayrollPeriodResponse]:
    """Periods with their progress and the reason they wait, one query for all of them."""
    if not periods:
        return []
    company = await db.get_one(Company, periods[0].company_id)
    rows = await db.execute(
        select(Payout.period_id, Payout.status, Payout.error_code)
        .where(Payout.period_id.in_([period.id for period in periods]))
        .order_by(Payout.priority, Payout.created_at, Payout.employee_id, Payout.id)
    )
    payouts_by_period: dict[uuid.UUID, list[tuple[PayoutStatus, str | None]]] = {}
    for period_id, status, error_code in rows:
        payouts_by_period.setdefault(period_id, []).append((status, error_code))
    return [
        _describe_period(period, company, payouts_by_period.get(period.id, []))
        for period in periods
    ]


async def describe_period(db: AsyncSession, period: PayrollPeriod) -> PayrollPeriodResponse:
    return (await describe_periods(db, [period]))[0]


def _describe_period(
    period: PayrollPeriod, company: Company, payouts: list[tuple[PayoutStatus, str | None]]
) -> PayrollPeriodResponse:
    statuses = [status for status, _ in payouts]
    progress = PeriodProgress(
        total=len(payouts),
        confirmed=statuses.count(PayoutStatus.CONFIRMED),
        in_progress=sum(status in IN_FLIGHT_STATUSES for status in statuses),
        waiting=statuses.count(PayoutStatus.PENDING),
        failed=statuses.count(PayoutStatus.FAILED),
        cancelled=statuses.count(PayoutStatus.CANCELLED),
    )
    response = PayrollPeriodResponse.model_validate(period)
    response.progress = progress
    response.payout_starts_at = payout_starts_at(period, company)
    if period.status is PayrollPeriodStatus.APPROVED and response.payout_starts_at > datetime.now(
        UTC
    ):
        response.problem = WAITING_FOR_PAYOUT_DAY
    else:
        response.problem = _period_problem(payouts)
    return response


WAITING_FOR_PAYOUT_DAY = Problem(
    code="waiting_for_payout_day",
    message="Payouts start on the payout day of the company, at payout_starts_at. Send them "
    "now with the process button if they are needed earlier",
    resolution=Resolution.WAIT,
)


def _period_problem(payouts: list[tuple[PayoutStatus, str | None]]) -> Problem | None:
    waiting = [describe(code) for status, code in payouts if status is PayoutStatus.PENDING]
    problems = [problem for problem in waiting if problem is not None]
    # The queue stops at the first payout the company must solve, an employee holds only their own
    for problem in problems:
        if problem.resolution is not Resolution.EMPLOYEE:
            return problem
    if problems:
        return problems[0]
    failed = [code for status, code in payouts if status is PayoutStatus.FAILED]
    return describe(failed[0] or "employee_not_payable") if failed else None


async def _period_payouts(db: AsyncSession, period_id: uuid.UUID) -> list[Payout]:
    result = await db.scalars(
        select(Payout)
        .where(Payout.period_id == period_id)
        .order_by(Payout.priority, Payout.created_at, Payout.employee_id, Payout.id)
    )
    return list(result)


async def _calculate_lines(
    db: AsyncSession,
    wallet: WalletClient,
    rate_provider: ExchangeRateProvider,
    period: PayrollPeriod,
    *,
    persist: bool,
    require_payees: bool = False,
) -> list[_CalculatedLine]:
    rows = await db.execute(
        select(Employee, SalarySetting, EmployeeAddress)
        .outerjoin(SalarySetting, SalarySetting.employee_id == Employee.id)
        .outerjoin(
            EmployeeAddress,
            and_(
                EmployeeAddress.employee_id == Employee.id,
                EmployeeAddress.status == AddressStatus.VERIFIED,
            ),
        )
        # The archive is not a payee at all, not even an excluded one
        .where(
            Employee.company_id == period.company_id,
            Employee.status != EmployeeStatus.DISMISSED,
        )
        .order_by(Employee.id)
    )
    employee_rows = list(rows)
    currencies = {setting.currency for _, setting, _ in employee_rows if setting is not None}
    try:
        quotes = await rate_provider.get_rates(currencies)
    except (RateUnavailableError, KeyError, ValueError) as exc:
        raise ExchangeRateUnavailableError from exc
    if currencies.difference(quotes):
        raise ExchangeRateUnavailableError

    company = await db.get(Company, period.company_id)
    if persist and company is not None and not company.wallet_account_id:
        raise WalletNotInitializedError

    calculated: list[_CalculatedLine] = []
    payable_count = 0
    for employee, setting, address in employee_rows:
        if setting is None:
            calculated.append(
                _CalculatedLine(
                    PayrollPeriodPreviewLine(
                        employee_id=employee.id,
                        full_name=employee.full_name,
                        currency=None,
                        fiat_amount=None,
                        amount_zat=None,
                        rate=None,
                        rate_observed_at=None,
                        rate_source=None,
                        network_fee_zat=None,
                        payable=False,
                        reason="salary_not_configured",
                    ),
                    employee.id,
                    None,
                    None,
                    None,
                )
            )
            continue
        quote = validate_quote(quotes[setting.currency])
        amount_zat = fiat_to_zatoshi(setting.amount, quote)

        reason = None
        if employee.status is not EmployeeStatus.ACTIVE:
            reason = "employee_not_active"
        elif address is None:
            reason = "verified_address_missing"
        fee_zat = 0
        payout_data = None
        if reason is None:
            if company is None or not company.wallet_account_id:
                reason = "company_wallet_not_initialized"
            else:
                fee_zat = await estimate_fee(
                    wallet, company.wallet_account_id, address.address, amount_zat
                )
                payslip_id = payslip_id_for(period.id, employee.id)
                proof = build_payslip_proof(
                    PayslipDocument(
                        payslip_id=payslip_id,
                        employee_id=employee.id,
                        period_start=period.period_start,
                        period_end=period.period_end,
                        salary_amount=setting.amount,
                        currency=setting.currency,
                        zec_amount_zatoshi=amount_zat,
                        rate_fiat_per_zec=quote.fiat_per_zec,
                        rate_observed_at=quote.observed_at,
                        rate_source=quote.source,
                    )
                )
                payout_data = PayoutData(
                    employee_id=employee.id,
                    kind=PayoutKind.SALARY,
                    source_id=period.id,
                    amount_zat=amount_zat,
                    fiat_amount=setting.amount,
                    currency=setting.currency,
                    rate=quote.fiat_per_zec,
                    memo=proof.memo,
                    period_id=period.id,
                    rate_observed_at=quote.observed_at,
                    rate_source=quote.source,
                    network_fee_zat=fee_zat,
                    priority=setting.priority,
                    # **Important: frozen here, a later address change applies to later periods
                    address=address.address,
                )
                payable_count += 1
        line = PayrollPeriodPreviewLine(
            employee_id=employee.id,
            full_name=employee.full_name,
            currency=setting.currency,
            fiat_amount=setting.amount,
            amount_zat=amount_zat,
            rate=quote.fiat_per_zec,
            rate_observed_at=quote.observed_at,
            rate_source=quote.source,
            network_fee_zat=fee_zat if reason is None else None,
            payable=reason is None,
            reason=reason,
        )
        calculated.append(_CalculatedLine(line, employee.id, setting.currency, quote, payout_data))

    if require_payees and payable_count == 0:
        raise PayrollPeriodHasNoPayeesError
    return calculated


async def estimate_fee(wallet: WalletClient, account_id: str, address: str, amount_zat: int) -> int:
    """Network fee of one payout. Wallet errors are raised as they are: locked, down, syncing."""
    fee_zat = await wallet.estimate_fee(account_id, address, amount_zat)
    if fee_zat < 0 or fee_zat > MAX_MONEY_ZAT:
        raise WalletProtocolError("The wallet returned an impossible network fee")
    return fee_zat


def validate_quote(quote: RateQuote) -> RateQuote:
    """Accept only a fresh, sane market rate, rounded the way it is stored."""
    if (
        not isinstance(quote.fiat_per_zec, Decimal)
        or not quote.fiat_per_zec.is_finite()
        or quote.fiat_per_zec <= 0
        or quote.fiat_per_zec >= Decimal("1000000000000")
        or not isinstance(quote.source, str)
        or not quote.source.strip()
        or len(quote.source) > 128
        or not isinstance(quote.observed_at, datetime)
        or quote.observed_at.tzinfo is None
        or quote.observed_at.utcoffset() is None
        or (datetime.now(UTC) - quote.observed_at).total_seconds()
        > payroll_settings.rates_max_age_seconds
        or (quote.observed_at - datetime.now(UTC)).total_seconds()
        > payroll_settings.rates_max_future_seconds
    ):
        raise ExchangeRateUnavailableError
    quote = RateQuote(
        fiat_per_zec=quote.fiat_per_zec.quantize(Decimal("0.000000000001"), rounding=ROUND_HALF_UP),
        observed_at=quote.observed_at.astimezone(UTC),
        source=quote.source.strip(),
    )
    if quote.fiat_per_zec <= 0:
        raise ExchangeRateUnavailableError
    return quote


def fiat_to_zatoshi(amount: Decimal, quote: RateQuote) -> int:
    amount_zat = int(
        (amount / quote.fiat_per_zec * ZATOSHI_PER_ZEC).quantize(
            Decimal("1"), rounding=ROUND_HALF_UP
        )
    )
    if amount_zat <= 0 or amount_zat > MAX_MONEY_ZAT:
        raise AmountOutOfRangeError
    return amount_zat


def _make_preview(
    period: PayrollPeriodResponse, lines: list[PayrollPeriodPreviewLine]
) -> PayrollPeriodPreview:
    fiat_totals: dict[Currency, Decimal] = {}
    total_zat = fee_zat = payout_count = 0
    for line in lines:
        if not line.payable or line.currency is None or line.fiat_amount is None:
            continue
        fiat_totals[line.currency] = fiat_totals.get(line.currency, Decimal(0)) + line.fiat_amount
        total_zat += line.amount_zat or 0
        fee_zat += line.network_fee_zat or 0
        payout_count += 1
    return PayrollPeriodPreview(
        period=period,
        lines=lines,
        total_fiat_by_currency=fiat_totals,
        total_zat=total_zat,
        estimated_fee_zat=fee_zat,
        total_with_fees_zat=total_zat + fee_zat,
        payout_count=payout_count,
    )


async def _approved_preview(db: AsyncSession, period: PayrollPeriod) -> PayrollPeriodPreview:
    """The frozen payouts of an approved period, the market and the wallet are not asked."""
    rows = await db.execute(
        select(Payout, Employee.full_name)
        .join(Employee, Employee.id == Payout.employee_id)
        .where(Payout.period_id == period.id)
        .order_by(Payout.priority, Payout.created_at, Payout.employee_id, Payout.id)
    )
    lines = [
        PayrollPeriodPreviewLine(
            employee_id=payout.employee_id,
            full_name=full_name,
            currency=payout.currency,
            fiat_amount=payout.fiat_amount,
            amount_zat=payout.amount_zat,
            rate=payout.rate,
            rate_observed_at=payout.rate_observed_at,
            rate_source=payout.rate_source,
            network_fee_zat=payout.network_fee_zat,
            payable=True,
            reason=None,
        )
        for payout, full_name in rows
    ]
    return _make_preview(await describe_period(db, period), lines)
