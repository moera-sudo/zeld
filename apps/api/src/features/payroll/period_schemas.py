# SPDX-License-Identifier: AGPL-3.0-or-later
import uuid
from datetime import date, datetime
from decimal import Decimal
from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field, model_validator

from src.features.payouts.schemas import PayoutResponse
from src.features.payroll.models import PayrollPeriodStatus
from src.features.team.constants import Currency


class PayrollPeriodCreate(BaseModel):
    period_start: date
    period_end: date

    @model_validator(mode="after")
    def valid_period(self) -> PayrollPeriodCreate:
        if self.period_end < self.period_start:
            raise ValueError("period_end must not be earlier than period_start")
        return self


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


class PayrollPeriodPreviewLine(BaseModel):
    employee_id: uuid.UUID
    employee_name: str
    currency: Currency | None
    salary_amount: Decimal | None
    zec_amount_zatoshi: int | None
    rate_fiat_per_zec: Decimal | None
    rate_observed_at: datetime | None
    rate_source: str | None
    network_fee_zatoshi: int | None
    payable: bool
    reason: str | None


class PayrollPeriodPreview(BaseModel):
    period: PayrollPeriodResponse
    lines: list[PayrollPeriodPreviewLine]
    total_fiat_by_currency: dict[Currency, Decimal]
    total_zatoshi: Annotated[int, Field(ge=0)]
    estimated_fee_zatoshi: Annotated[int, Field(ge=0)]
    total_with_fees_zatoshi: Annotated[int, Field(ge=0)]
    payout_count: int = Field(ge=0)


class PayrollPeriodProcessResponse(BaseModel):
    period: PayrollPeriodResponse
    payouts: list[PayoutResponse]
