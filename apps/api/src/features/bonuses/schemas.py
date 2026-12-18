# SPDX-License-Identifier: AGPL-3.0-or-later
from datetime import datetime
from decimal import Decimal
from typing import Annotated
from uuid import UUID

from pydantic import BaseModel, BeforeValidator, ConfigDict, Field, StringConstraints

from src.features.bonuses.constants import BonusStatus
from src.features.payouts.schemas import PayoutResponse
from src.features.team.constants import Currency


def _reject_float(value: object) -> object:
    if isinstance(value, float):
        raise ValueError('send the amount as a string, e.g. "150.00"')
    return value


class CreateBonusRequest(BaseModel):
    employee_id: UUID
    amount: Annotated[
        Decimal,
        BeforeValidator(_reject_float),
        Field(gt=Decimal("0"), max_digits=18, decimal_places=2, examples=["150.00"]),
    ]
    currency: Currency
    reason: Annotated[str | None, StringConstraints(strip_whitespace=True, max_length=200)] = Field(
        default=None, description="Private note, encrypted, never sent to the chain"
    )


class BonusResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    employee_id: UUID
    amount: Decimal
    currency: Currency
    reason: str | None
    status: BonusStatus = Field(
        description="`draft`: can be cancelled, `approved`: the payout is frozen, "
        "`cancelled`: will never be paid"
    )
    payout_id: UUID | None
    created_at: datetime
    approved_at: datetime | None


class BonusPayResponse(BaseModel):
    bonus: BonusResponse
    payout: PayoutResponse = Field(
        description="A wallet refusal is not an HTTP error: see `status` and `error_code`"
    )
