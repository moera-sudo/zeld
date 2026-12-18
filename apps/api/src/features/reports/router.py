# SPDX-License-Identifier: AGPL-3.0-or-later
# Reports for the accountant: tax estimate and balance forecast.
from datetime import UTC, datetime
from decimal import Decimal

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from src.config.database import get_db
from src.dependencies import get_wallet, require_accountant
from src.exceptions import UnauthorizedError, error_responses
from src.features.auth.exceptions import AccountantOnlyError
from src.features.auth.service import CurrentAuth
from src.features.payroll.exceptions import ExchangeRateUnavailableError
from src.features.payroll.rates import ExchangeRateProvider, get_exchange_rate_provider
from src.features.reports import service as reports_service
from src.features.reports.config import report_settings
from src.features.reports.exceptions import InvalidReportParameterError
from src.features.reports.schemas import ForecastReport, TaxReport
from src.wallet.client import WalletClient

router = APIRouter(prefix="/reports", tags=["Reports"])
access_errors = (UnauthorizedError, AccountantOnlyError)


@router.get(
    "/taxes",
    response_model=TaxReport,
    summary="Tax estimate of paid income",
    description=(
        "Accountant only. Sums confirmed salaries and bonuses of the calendar year (UTC) per "
        "employee and currency and applies one flat rate. Without `rate_percent` the "
        "REPORTS_TAX_RATE_PERCENT setting is used. For planning only."
    ),
    responses=error_responses(*access_errors, InvalidReportParameterError),
)
async def get_tax_report(
    year: int | None = Query(default=None, ge=2000, le=2200),
    rate_percent: Decimal | None = Query(
        default=None, ge=0, le=100, max_digits=5, decimal_places=2
    ),
    auth: CurrentAuth = Depends(require_accountant),
    db: AsyncSession = Depends(get_db),
) -> TaxReport:
    return await reports_service.tax_report(
        db,
        auth.company.id,
        year or datetime.now(UTC).year,
        rate_percent if rate_percent is not None else report_settings.reports_tax_rate_percent,
    )


@router.get(
    "/forecast",
    response_model=ForecastReport,
    summary="Forecast of the company balance",
    description=(
        "Accountant only. Monthly payroll of active employees at today's rate plus the average "
        "fee, compared with the spendable balance minus payouts already approved. Shows how "
        "many months are covered and how much to top up. Without the wallet the balance "
        "fields are empty."
    ),
    responses=error_responses(
        *access_errors, InvalidReportParameterError, ExchangeRateUnavailableError
    ),
)
async def get_forecast(
    months: int = Query(default=3, ge=1),
    auth: CurrentAuth = Depends(require_accountant),
    wallet: WalletClient = Depends(get_wallet),
    rate_provider: ExchangeRateProvider = Depends(get_exchange_rate_provider),
    db: AsyncSession = Depends(get_db),
) -> ForecastReport:
    if months > report_settings.reports_max_forecast_months:
        raise InvalidReportParameterError
    return await reports_service.forecast(db, wallet, rate_provider, auth.company, months)
