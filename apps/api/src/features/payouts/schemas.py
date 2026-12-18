# SPDX-License-Identifier: AGPL-3.0-or-later
from dataclasses import dataclass, field
from datetime import datetime
from decimal import Decimal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

from src.features.payouts.constants import PayoutKind, PayoutStatus
from src.features.team.constants import Currency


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
    # Payroll period UUID used as the queue run ID; absent for legacy/manual payouts.
    run_id: UUID | None = None
    priority: int = 1000
    # Verified address at approval. Given, it is final for this payout, see address_from_approval
    address: str | None = field(default=None, repr=False)

    @property
    def idempotency_key(self) -> str:
        if self.kind is PayoutKind.SALARY:
            run_id = self.run_id or self.period_id
            if run_id is not None:
                return f"{run_id}:{self.employee_id}"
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
