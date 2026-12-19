# SPDX-License-Identifier: AGPL-3.0-or-later
import uuid
from datetime import date, datetime
from decimal import Decimal
from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field, model_validator

from src.features.payouts.schemas import PayoutResponse
from src.features.payroll.models import PayrollPeriodStatus
from src.features.team.constants import Currency
from src.problems import Problem


class PayrollPeriodCreate(BaseModel):
    period_start: date
    period_end: date

    @model_validator(mode="after")
    def valid_period(self) -> PayrollPeriodCreate:
        if self.period_end < self.period_start:
            raise ValueError("period_end must not be earlier than period_start")
        return self


class PeriodProgress(BaseModel):
    total: int = Field(default=0, ge=0, description="Payouts of the period")
    confirmed: int = Field(default=0, ge=0, description="Final, the employee has the money")
    in_progress: int = Field(default=0, ge=0, description="Sent or being sent")
    waiting: int = Field(default=0, ge=0, description="Not sent yet, see `problem`")
    failed: int = Field(default=0, ge=0, description="Not paid, retry them on the payouts page")
    cancelled: int = Field(default=0, ge=0, description="Cancelled by the accountant, not paid")


class PayrollPeriodResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    period_start: date
    period_end: date
    status: PayrollPeriodStatus
    approved_by_user_id: uuid.UUID | None
    approved_at: datetime | None
    processing_started_at: datetime | None
    completed_at: datetime | None
    excluded_payee_count: int = Field(ge=0)
    created_at: datetime
    progress: PeriodProgress = Field(default_factory=PeriodProgress)
    payout_starts_at: datetime | None = Field(
        default=None,
        description="When the scheduler starts the payouts: the first payout day of the company "
        "on or after the last day of the period, at PAYOUT_START_HOUR local time",
    )
    problem: Problem | None = Field(
        default=None,
        description="Why the period does not move, in plain words: the reason of the first "
        "waiting payout in the order of priority, or of a failed one. Empty while all is well",
    )


class PayrollPeriodPreviewLine(BaseModel):
    employee_id: uuid.UUID
    full_name: str
    currency: Currency | None
    fiat_amount: Decimal | None
    amount_zat: int | None
    rate: Decimal | None
    rate_observed_at: datetime | None
    rate_source: str | None
    network_fee_zat: int | None
    payable: bool
    reason: str | None


class PayrollPeriodPreview(BaseModel):
    period: PayrollPeriodResponse
    lines: list[PayrollPeriodPreviewLine]
    total_fiat_by_currency: dict[Currency, Decimal]
    total_zat: Annotated[int, Field(ge=0)]
    estimated_fee_zat: Annotated[int, Field(ge=0)]
    total_with_fees_zat: Annotated[int, Field(ge=0)]
    payout_count: int = Field(ge=0)


class PayrollPeriodProcessResponse(BaseModel):
    period: PayrollPeriodResponse
    payouts: list[PayoutResponse]
