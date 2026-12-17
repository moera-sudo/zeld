# SPDX-License-Identifier: AGPL-3.0-or-later
from pydantic import BaseModel, Field

from src.wallet.constants import MAX_MONEY_ZAT, MEMO_MAX_BYTES
from src.wallet.mock import MockFault


class DepositRequest(BaseModel):
    amount_zat: int = Field(gt=0, le=MAX_MONEY_ZAT, description="Amount in zatoshi")
    memo: str | None = Field(default=None, max_length=MEMO_MAX_BYTES)


class DepositResponse(BaseModel):
    txid: str = Field(description="Identifier of the simulated transaction")


class MineRequest(BaseModel):
    blocks: int = Field(default=1, ge=1, le=1000, description="How many blocks to add")


class MineResponse(BaseModel):
    height: int = Field(description="New height of the simulated chain")


class SentPaymentResponse(BaseModel):
    to: str
    amount_zat: int
    memo: str
    idempotency_key: str


class FaultRequest(BaseModel):
    fault: MockFault = Field(description="Failure to simulate once")
