# SPDX-License-Identifier: AGPL-3.0-or-later
"""Build, approve and execute immutable payroll periods."""

import uuid
from dataclasses import dataclass
from datetime import UTC, datetime
from decimal import ROUND_HALF_UP, Decimal

from sqlalchemy import and_, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from src.features.auth.service import CurrentAuth
from src.features.journal import service as journal_service
from src.features.payouts import service as payouts_service
from src.features.payouts.constants import PayoutKind, PayoutStatus
from src.features.payouts.exceptions import (
    EmployeeNotPayableError,
    PayoutAddressChangedError,
    PayoutPausedError,
)
from src.features.payouts.models import Payout
from src.features.payouts.schemas import PayoutData
from src.features.payroll.exceptions import (
    ExchangeRateUnavailableError,
    PayrollPeriodAlreadyExistsError,
    PayrollPeriodHasNoPayeesError,
    PayrollPeriodNotFoundError,
    PayrollPeriodStateError,
    PayrollPreviewUnavailableError,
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
)
from src.features.payroll.rates import ExchangeRateProvider, RateQuote, RateUnavailableError
from src.features.team.constants import AddressStatus, Currency, EmployeeStatus
from src.features.team.models import Company, Employee, EmployeeAddress
from src.wallet.client import WalletClient
from src.wallet.constants import MAX_MONEY_ZAT
from src.wallet.exceptions import WalletError

ZATOSHI_PER_ZEC = Decimal(100_000_000)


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
    return _make_preview(period, [result.line for result in lines])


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
        item.line.salary_amount is not None and not item.line.payable for item in calculated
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
    period = await get_period(db, company_id, period_id, lock=True)
    if period.status is PayrollPeriodStatus.APPROVED:
        period.status = PayrollPeriodStatus.PROCESSING
        period.processing_started_at = datetime.now(UTC)
        journal_service.add_entry(
            db,
            company_id,
            "payroll_period.processing",
            entity="payroll_period",
            entity_id=period.id,
        )
        await db.commit()
    elif period.status not in {PayrollPeriodStatus.PROCESSING, PayrollPeriodStatus.PARTIAL}:
        if period.status is not PayrollPeriodStatus.COMPLETED:
            raise PayrollPeriodStateError
        return period, await _period_payouts(db, period.id)

    period_payouts = await _period_payouts(db, period.id)
    for payout in period_payouts:
        if payout.status is PayoutStatus.PENDING:
            try:
                await payouts_service.execute(db, wallet, company_id, payout.id)
            except PayoutPausedError:
                # Stays pending with the reason in error_code, sent once the employee is ready
                continue
            except (EmployeeNotPayableError, PayoutAddressChangedError) as exc:
                current = await payouts_service.get_payout(db, company_id, payout.id, lock=True)
                current.status = PayoutStatus.FAILED
                current.error_code = exc.code
                await db.commit()
            else:
                current = await payouts_service.get_payout(db, company_id, payout.id)
                if current.error_code in {"insufficient_funds", "funds_pending"}:
                    # Preserve priority: leave this and all lower-priority payouts pending.
                    break
        elif payout.status in {PayoutStatus.SENT, PayoutStatus.UNKNOWN, PayoutStatus.SENDING}:
            await payouts_service.reconcile(db, wallet, company_id, payout.id)

    period_payouts = await _period_payouts(db, period.id)
    statuses = {item.status for item in period_payouts}
    period = await get_period(db, company_id, period.id, lock=True)
    if statuses and statuses == {PayoutStatus.CONFIRMED} and period.excluded_payee_count == 0:
        if period.status is not PayrollPeriodStatus.COMPLETED:
            period.status = PayrollPeriodStatus.COMPLETED
            period.completed_at = datetime.now(UTC)
            journal_service.add_entry(
                db,
                company_id,
                "payroll_period.completed",
                entity="payroll_period",
                entity_id=period.id,
            )
    elif (
        statuses
        and statuses <= {PayoutStatus.CONFIRMED, PayoutStatus.FAILED}
        and period.status is not PayrollPeriodStatus.PARTIAL
    ):
        period.status = PayrollPeriodStatus.PARTIAL
        period.completed_at = datetime.now(UTC)
        journal_service.add_entry(
            db,
            company_id,
            "payroll_period.partial",
            entity="payroll_period",
            entity_id=period.id,
        )
    await db.commit()
    return period, period_payouts


async def process_active_periods(
    db: AsyncSession, wallet: WalletClient, company_id: uuid.UUID
) -> list[tuple[PayrollPeriod, list[Payout]]]:
    """Periodic scheduler entry point for approved runs and runs waiting for funds."""
    period_ids = await db.scalars(
        select(PayrollPeriod.id)
        .where(
            PayrollPeriod.company_id == company_id,
            PayrollPeriod.status.in_(
                [PayrollPeriodStatus.APPROVED, PayrollPeriodStatus.PROCESSING]
            ),
        )
        .order_by(PayrollPeriod.approved_at, PayrollPeriod.id)
    )
    results = []
    for period_id in period_ids:
        results.append(await process_period(db, wallet, company_id, period_id))
    return results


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
        .where(Employee.company_id == period.company_id)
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
        raise PayrollPreviewUnavailableError("Company wallet is not initialized")

    calculated: list[_CalculatedLine] = []
    payable_count = 0
    for employee, setting, address in employee_rows:
        if setting is None:
            calculated.append(
                _CalculatedLine(
                    PayrollPeriodPreviewLine(
                        employee_id=employee.id,
                        employee_name=employee.full_name,
                        currency=None,
                        salary_amount=None,
                        zec_amount_zatoshi=None,
                        rate_fiat_per_zec=None,
                        rate_observed_at=None,
                        rate_source=None,
                        network_fee_zatoshi=None,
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
                try:
                    fee_zat = await wallet.estimate_fee(
                        company.wallet_account_id, address.address, amount_zat
                    )
                except WalletError as exc:
                    raise PayrollPreviewUnavailableError from exc
                if fee_zat < 0 or fee_zat > MAX_MONEY_ZAT:
                    raise PayrollPreviewUnavailableError("Wallet returned an invalid fee")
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
                    run_id=period.id,
                    priority=setting.priority,
                    # **Important: frozen here, a later address change applies to later periods
                    address=address.address,
                )
                payable_count += 1
        line = PayrollPeriodPreviewLine(
            employee_id=employee.id,
            employee_name=employee.full_name,
            currency=setting.currency,
            salary_amount=setting.amount,
            zec_amount_zatoshi=amount_zat,
            rate_fiat_per_zec=quote.fiat_per_zec,
            rate_observed_at=quote.observed_at,
            rate_source=quote.source,
            network_fee_zatoshi=fee_zat if reason is None else None,
            payable=reason is None,
            reason=reason,
        )
        calculated.append(_CalculatedLine(line, employee.id, setting.currency, quote, payout_data))

    if require_payees and payable_count == 0:
        raise PayrollPeriodHasNoPayeesError
    return calculated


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
        or (datetime.now(UTC) - quote.observed_at).total_seconds() > 300
        or (quote.observed_at - datetime.now(UTC)).total_seconds() > 60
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
        raise PayrollPreviewUnavailableError("Converted salary is outside the wallet limits")
    return amount_zat


def _make_preview(
    period: PayrollPeriod, lines: list[PayrollPeriodPreviewLine]
) -> PayrollPeriodPreview:
    fiat_totals: dict[Currency, Decimal] = {}
    total_zat = fee_zat = payout_count = 0
    for line in lines:
        if not line.payable or line.currency is None or line.salary_amount is None:
            continue
        fiat_totals[line.currency] = fiat_totals.get(line.currency, Decimal(0)) + line.salary_amount
        total_zat += line.zec_amount_zatoshi or 0
        fee_zat += line.network_fee_zatoshi or 0
        payout_count += 1
    return PayrollPeriodPreview(
        period=period,
        lines=lines,
        total_fiat_by_currency=fiat_totals,
        total_zatoshi=total_zat,
        estimated_fee_zatoshi=fee_zat,
        total_with_fees_zatoshi=total_zat + fee_zat,
        payout_count=payout_count,
    )


async def _approved_preview(db: AsyncSession, period: PayrollPeriod) -> PayrollPeriodPreview:
    payouts = await _period_payouts(db, period.id)
    employee_by_id: dict[uuid.UUID, Employee] = {}
    for payout in payouts:
        employee = await db.get(Employee, payout.employee_id)
        if employee is not None:
            employee_by_id[payout.employee_id] = employee
    lines = [
        PayrollPeriodPreviewLine(
            employee_id=payout.employee_id,
            employee_name=employee_by_id[payout.employee_id].full_name,
            currency=payout.currency,
            salary_amount=payout.fiat_amount,
            zec_amount_zatoshi=payout.amount_zat,
            rate_fiat_per_zec=payout.rate,
            rate_observed_at=payout.rate_observed_at,
            rate_source=payout.rate_source,
            network_fee_zatoshi=payout.network_fee_zat,
            payable=True,
            reason=None,
        )
        for payout in payouts
        if payout.employee_id in employee_by_id
    ]
    return _make_preview(period, lines)
