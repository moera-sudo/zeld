# SPDX-License-Identifier: AGPL-3.0-or-later
from datetime import datetime
from decimal import Decimal
from typing import Annotated
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, SecretStr, StringConstraints

from src.features.payouts.constants import PayoutKind, PayoutStatus
from src.features.team.constants import AddressStatus, Currency, EmployeeStatus


class EmployeeProfileResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    full_name: str
    job_title: str | None
    status: EmployeeStatus


class AddAddressRequest(BaseModel):
    address: Annotated[
        str, StringConstraints(strip_whitespace=True, min_length=1, max_length=1000)
    ] = Field(description="Unified Address with an Orchard receiver", examples=["utest1..."])


class ConfirmAddressRequest(BaseModel):
    code: SecretStr = Field(
        min_length=6, max_length=6, description="6 digits from the memo", examples=["042137"]
    )


class AddressResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    address: str
    status: AddressStatus = Field(
        description=(
            "`pending`: waits for the code, `verified`: receives payouts, `failed`: too many "
            "wrong codes, request a new transfer"
        )
    )
    code_expires_at: datetime = Field(description="After this time request a new transfer")
    attempts_left: int
    verified_at: datetime | None


class MyPayoutResponse(BaseModel):
    """A payout as the employee sees it: no internal error codes, the company wallet or the memo."""

    model_config = ConfigDict(from_attributes=True)

    id: UUID
    kind: PayoutKind = Field(description="`salary` or `bonus`")
    status: PayoutStatus = Field(
        description="`pending` and `sending`: on the way, `sent`: in the network, "
        "`confirmed`: final, `failed`: not paid, ask the accountant"
    )
    amount_zat: int
    fiat_amount: Decimal
    currency: Currency
    rate: Decimal = Field(description="Price of 1 ZEC used for this payout")
    txid: str | None
    created_at: datetime
    sent_at: datetime | None
    confirmed_at: datetime | None
