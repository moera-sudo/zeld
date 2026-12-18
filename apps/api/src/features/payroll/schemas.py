# SPDX-License-Identifier: AGPL-3.0-or-later
from decimal import Decimal
from typing import Annotated
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

from src.features.team.constants import Currency

SalaryAmount = Annotated[
    Decimal,
    Field(gt=Decimal("0"), max_digits=18, decimal_places=2, description="Positive fiat amount"),
]
Priority = Annotated[int, Field(ge=1, le=1000, description="1 is the highest priority")]


class SalarySettingRequest(BaseModel):
    amount: SalaryAmount
    currency: Currency
    priority: Priority


class SalarySettingResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    employee_id: UUID
    amount: Decimal
    currency: Currency
    priority: int
