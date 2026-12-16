# SPDX-License-Identifier: AGPL-3.0-or-later
from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field, SecretStr, StringConstraints, field_validator

from src.wallet.constants import (
    IDEMPOTENCY_KEY_MAX_LENGTH,
    MAX_MONEY_ZAT,
    MEMO_MAX_BYTES,
    SendState,
)

# repr=False keeps amounts, addresses and memos out of logs and tracebacks
Zatoshi = Annotated[int, Field(ge=0, le=MAX_MONEY_ZAT, strict=True, repr=False)]


class WalletModel(BaseModel):
    model_config = ConfigDict(frozen=True, hide_input_in_errors=True)


class WalletStatus(WalletModel):
    network: str
    # False when lightwalletd cannot be reached
    connected: bool
    initialized: bool
    account_id: str | None = None
    # Receiving money is blocked until the accountant proves the seed phrase is written down
    seed_confirmed: bool
    locked: bool
    synced: bool
    chain_height: int
    scanned_height: int


class CreatedWallet(WalletModel):
    account_id: str
    seed_phrase: SecretStr
    birthday_height: int


class ImportedWallet(WalletModel):
    account_id: str


class Balance(WalletModel):
    spendable_zat: Zatoshi
    # Incoming money and change that wait for confirmations
    pending_zat: Zatoshi


class AddressInfo(WalletModel):
    valid: bool
    network: str | None = None
    has_orchard: bool = False


class SendRequest(WalletModel):
    to: str = Field(min_length=1, max_length=1000, repr=False)
    amount_zat: Annotated[int, Field(gt=0, le=MAX_MONEY_ZAT, strict=True, repr=False)]
    memo: str = Field(default="", repr=False)
    idempotency_key: Annotated[
        str, StringConstraints(min_length=1, max_length=IDEMPOTENCY_KEY_MAX_LENGTH)
    ]

    @field_validator("memo")
    @classmethod
    def _fits_into_memo_field(cls, value: str) -> str:
        if len(value.encode()) > MEMO_MAX_BYTES:
            raise ValueError(f"memo is longer than {MEMO_MAX_BYTES} bytes")
        if "\x00" in value:
            raise ValueError("memo must not contain zero bytes")
        return value


class SendResult(WalletModel):
    idempotency_key: str
    state: SendState
    txid: str | None = None
    confirmations: int = 0
    expiry_height: int | None = None
    # Grows only when an expired transaction is replaced by a new one
    attempt: int = 1


class IncomingPayment(WalletModel):
    txid: str
    amount_zat: Zatoshi
    memo: str | None = Field(default=None, repr=False)
    # Empty while the transaction is in the mempool
    height: int | None = None
