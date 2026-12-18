# SPDX-License-Identifier: AGPL-3.0-or-later
from dataclasses import dataclass, field
from datetime import datetime
from decimal import Decimal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, computed_field

from src.features.payouts.constants import PayoutKind, PayoutStatus
from src.features.payouts.problems import describe
from src.features.team.constants import Currency
from src.problems import Problem


@dataclass(frozen=True)
class PayoutData:
    """What the payroll passes to `prepare`. Amounts are hidden from logs and tracebacks."""

    employee_id: UUID
    kind: PayoutKind
    # Id of the pay period for a salary, id of the bonus for a bonus
    source_id: UUID
    amount_zat: int = field(repr=False)
    fiat_amount: Decimal = field(repr=False)
    currency: Currency
    rate: Decimal
    memo: str = field(repr=False)
    period_id: UUID | None = None
    rate_observed_at: datetime | None = None
    rate_source: str = "manual"
    network_fee_zat: int = 0
    priority: int = 1000
    # Verified address at approval. Given, it is final for this payout, see address_from_approval
    address: str | None = field(default=None, repr=False)

    @property
    def idempotency_key(self) -> str:
        # **Important: the format is fixed by the security rules, the wallet stores it too
        if self.kind is PayoutKind.SALARY:
            return f"salary:{self.employee_id}:{self.source_id}"
        return f"bonus:{self.source_id}"


class PayoutResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    employee_id: UUID
    kind: PayoutKind
    status: PayoutStatus = Field(
        description=(
            "`pending`: can be sent, `sending`: the wallet is working, `unknown`: the answer was "
            "lost, the wallet is being asked, `sent`: waits for confirmations, `confirmed`: "
            "final, `failed`: refused, see `error_code`"
        )
    )
    error_code: str | None = Field(
        description="Why the last attempt did not succeed", examples=["insufficient_funds"]
    )
    amount_zat: int
    network_fee_zat: int | None
    fiat_amount: Decimal
    currency: Currency
    rate: Decimal = Field(description="Price of 1 ZEC used for this payout")
    rate_observed_at: datetime | None
    rate_source: str
    txid: str | None
    attempt: int = Field(description="Number of the transaction, usually 1")
    created_at: datetime
    sent_at: datetime | None
    confirmed_at: datetime | None

    @computed_field(
        description="Why the payout waits or failed, in plain words. Empty while it moves normally"
    )
    @property
    def problem(self) -> Problem | None:
        if self.status in (PayoutStatus.SENT, PayoutStatus.CONFIRMED):
            return None
        return describe(self.error_code)
