# SPDX-License-Identifier: AGPL-3.0-or-later
# Tax estimate of paid income and a forecast of how long the company balance lasts.
import logging
import uuid
from collections import defaultdict
from datetime import UTC, datetime
from decimal import ROUND_HALF_UP, Decimal

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from src.features.payouts import service as payouts_service
from src.features.payouts.constants import PayoutStatus
from src.features.payouts.models import Payout
from src.features.payroll import period_service
from src.features.payroll.exceptions import ExchangeRateUnavailableError
from src.features.payroll.models import SalarySetting
from src.features.payroll.rates import ExchangeRateProvider, RateUnavailableError
from src.features.reports.schemas import (
    ForecastMonth,
    ForecastReport,
    TaxLine,
    TaxReport,
    TaxTotal,
)
from src.features.team.constants import Currency, EmployeeStatus
from src.features.team.models import Company, Employee
from src.wallet.client import WalletClient
from src.wallet.exceptions import WalletError

logger = logging.getLogger(__name__)

CENT = Decimal("0.01")
# Employees who will be paid once their address check ends
FORECAST_STATUSES = (EmployeeStatus.ACTIVE, EmployeeStatus.PENDING_VERIFICATION)
# Recent payouts used for the average fee
FEE_SAMPLE_SIZE = 50


async def tax_report(
    db: AsyncSession, company_id: uuid.UUID, year: int, rate_percent: Decimal
) -> TaxReport:
    start = datetime(year, 1, 1, tzinfo=UTC)
    end = datetime(year + 1, 1, 1, tzinfo=UTC)
    rows = await db.execute(
        select(Payout, Employee)
        .join(Employee, Employee.id == Payout.employee_id)
        .where(
            Payout.company_id == company_id,
            Payout.status == PayoutStatus.CONFIRMED,
            Payout.confirmed_at >= start,
            Payout.confirmed_at < end,
        )
    )
    # Amounts are encrypted, so they are summed here and not in SQL
    sums: dict[tuple[uuid.UUID, Currency], list] = {}
    names: dict[uuid.UUID, str] = {}
    for payout, employee in rows:
        names[employee.id] = employee.full_name
        line = sums.setdefault((employee.id, payout.currency), [0, Decimal(0), 0])
        line[0] += 1
        line[1] += payout.fiat_amount
        line[2] += payout.amount_zat

    rate = rate_percent / Decimal(100)
    lines = [
        TaxLine(
            employee_id=employee_id,
            employee_name=names[employee_id],
            currency=currency,
            payout_count=count,
            gross_fiat=gross.quantize(CENT),
            gross_zatoshi=zatoshi,
            estimated_tax=_tax(gross, rate),
        )
        for (employee_id, currency), (count, gross, zatoshi) in sums.items()
    ]
    lines.sort(key=lambda line: (line.currency.value, line.employee_name))
    totals: dict[Currency, Decimal] = defaultdict(Decimal)
    for line in lines:
        totals[line.currency] += line.gross_fiat
    return TaxReport(
        year=year,
        rate_percent=rate_percent,
        lines=lines,
        totals=[
            TaxTotal(currency=currency, gross_fiat=gross, estimated_tax=_tax(gross, rate))
            for currency, gross in sorted(totals.items())
        ],
    )


async def forecast(
    db: AsyncSession,
    wallet: WalletClient,
    rate_provider: ExchangeRateProvider,
    company: Company,
    months: int,
) -> ForecastReport:
    settings = list(
        await db.scalars(
            select(SalarySetting)
            .join(Employee, Employee.id == SalarySetting.employee_id)
            .where(Employee.company_id == company.id, Employee.status.in_(FORECAST_STATUSES))
        )
    )
    fiat_by_currency: dict[Currency, Decimal] = defaultdict(Decimal)
    for setting in settings:
        fiat_by_currency[setting.currency] += setting.amount
    monthly_zat = await _to_zatoshi(rate_provider, fiat_by_currency)
    fee = await _average_fee(db, company.id)
    need = monthly_zat + fee * len(settings)
    committed = await _committed_zatoshi(db, company.id)

    spendable = pending = None
    if company.wallet_account_id:
        try:
            balance = await wallet.get_balance(company.wallet_account_id)
            spendable, pending = balance.spendable_zat, balance.pending_zat
        except WalletError as exc:
            logger.warning("Forecast without balance: %s", exc.code)

    free = spendable - committed if spendable is not None else None
    forecast_months = [
        ForecastMonth(
            month=month,
            need_zatoshi=need,
            balance_after_zatoshi=free - need * month if free is not None else None,
        )
        for month in range(1, months + 1)
    ]
    months_covered = shortfall = None
    if free is not None:
        months_covered = max(free, 0) // need if need else None
        shortfall = max(need * months - free, 0)
    return ForecastReport(
        months=forecast_months,
        monthly_fiat_by_currency={
            key: value.quantize(CENT) for key, value in fiat_by_currency.items()
        },
        monthly_payroll_zatoshi=monthly_zat,
        estimated_fee_per_payout_zatoshi=fee,
        employees_counted=len(settings),
        committed_zatoshi=committed,
        spendable_zatoshi=spendable,
        pending_zatoshi=pending,
        months_covered=months_covered,
        shortfall_zatoshi=shortfall,
    )


async def _to_zatoshi(
    rate_provider: ExchangeRateProvider, fiat_by_currency: dict[Currency, Decimal]
) -> int:
    if not fiat_by_currency:
        return 0
    try:
        quotes = await rate_provider.get_rates(set(fiat_by_currency))
        return sum(
            period_service.fiat_to_zatoshi(amount, period_service.validate_quote(quotes[currency]))
            for currency, amount in fiat_by_currency.items()
        )
    except (RateUnavailableError, KeyError, ValueError) as exc:
        raise ExchangeRateUnavailableError from exc


async def _average_fee(db: AsyncSession, company_id: uuid.UUID) -> int:
    fees = [
        fee
        for fee in await db.scalars(
            select(Payout.network_fee_zat)
            .where(Payout.company_id == company_id)
            .order_by(Payout.created_at.desc())
            .limit(FEE_SAMPLE_SIZE)
        )
        if fee
    ]
    return sum(fees) // len(fees) if fees else 0


async def _committed_zatoshi(db: AsyncSession, company_id: uuid.UUID) -> int:
    """Approved but unsent payouts with their fees, plus those whose outcome is unknown."""
    pending = await db.scalars(
        select(Payout).where(Payout.company_id == company_id, Payout.status == PayoutStatus.PENDING)
    )
    waiting = sum(payout.amount_zat + (payout.network_fee_zat or 0) for payout in pending)
    return waiting + await payouts_service.get_reserved_amount(db, company_id)


def _tax(gross: Decimal, rate: Decimal) -> Decimal:
    return (gross * rate).quantize(CENT, rounding=ROUND_HALF_UP)
