# SPDX-License-Identifier: AGPL-3.0-or-later
from decimal import Decimal
from uuid import UUID

from pydantic import BaseModel, Field

from src.features.team.constants import Currency

TAX_DISCLAIMER = (
    "An estimate with one flat rate for planning. It is not tax advice and ignores deductions, "
    "brackets and local rules."
)


class TaxLine(BaseModel):
    employee_id: UUID
    full_name: str
    currency: Currency
    payout_count: int
    fiat_amount: Decimal = Field(description="Confirmed salaries and bonuses in the year")
    amount_zat: int
    estimated_tax: Decimal


class TaxTotal(BaseModel):
    currency: Currency
    fiat_amount: Decimal
    estimated_tax: Decimal


class TaxReport(BaseModel):
    year: int
    rate_percent: Decimal
    lines: list[TaxLine]
    totals: list[TaxTotal]
    disclaimer: str = TAX_DISCLAIMER


class ForecastMonth(BaseModel):
    month: int = Field(description="1 is the next payroll")
    need_zat: int = Field(description="Payroll and fees of this month at today's rate")
    balance_after_zat: int | None = Field(
        description="What stays after this month, negative means a shortfall"
    )


class ForecastReport(BaseModel):
    months: list[ForecastMonth]
    monthly_fiat_by_currency: dict[Currency, Decimal]
    monthly_payroll_zat: int = Field(description="Salaries of active employees at today's rate")
    estimated_fee_per_payout_zat: int = Field(description="Average fee of recent payouts")
    employees_counted: int
    committed_zat: int = Field(
        description="Approved payouts not yet on the chain, including those with unknown outcome"
    )
    spendable_zat: int | None = Field(description="None when the wallet cannot be asked")
    pending_zat: int | None
    months_covered: int | None = Field(
        description="Full months the spendable balance pays after the committed payouts"
    )
    shortfall_zat: int | None = Field(
        description="Top-up needed to pay every forecast month, 0 when the money is enough"
    )
