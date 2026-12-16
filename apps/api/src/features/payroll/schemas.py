# SPDX-License-Identifier: AGPL-3.0-or-later
from datetime import UTC, date, datetime, time
from decimal import Decimal
from typing import Annotated
from uuid import UUID
from zoneinfo import ZoneInfo, available_timezones

from pydantic import AfterValidator, BaseModel, ConfigDict, Field, model_validator

from src.features.team.constants import Currency


def _known_timezone(value: str) -> str:
    if value not in available_timezones():
        raise ValueError("unknown IANA timezone")
    return value


Timezone = Annotated[str, AfterValidator(_known_timezone), Field(max_length=64)]
SalaryAmount = Annotated[
    Decimal,
    Field(gt=Decimal("0"), max_digits=18, decimal_places=2, description="Positive fiat amount"),
]
Priority = Annotated[int, Field(ge=1, le=1000, description="1 is the highest priority")]


class SalarySettingRequest(BaseModel):
    amount: SalaryAmount
    currency: Currency
    priority: Priority
    payout_date: date = Field(description="Local calendar date of the payout window")
    payout_time: time = Field(description="Local time of the payout window")
    timezone: Timezone = Field(description="IANA timezone, for example Asia/Almaty")

    @model_validator(mode="after")
    def payout_window_is_future(self) -> "SalarySettingRequest":
        if self.payout_time.tzinfo is not None:
            raise ValueError("payout_time must be a local time without a UTC offset")
        local_window = datetime.combine(self.payout_date, self.payout_time).replace(
            tzinfo=ZoneInfo(self.timezone)
        )
        if local_window.astimezone(UTC) <= datetime.now(UTC):
            raise ValueError("payout window must be in the future")
        return self


class SalarySettingResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    employee_id: UUID
    amount: Decimal
    currency: Currency
    priority: int
    payout_date: date
    payout_time: time
    timezone: str

