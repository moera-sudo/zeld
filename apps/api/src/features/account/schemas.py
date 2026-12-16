# SPDX-License-Identifier: AGPL-3.0-or-later
from typing import Annotated

from pydantic import BaseModel, Field, SecretStr, field_validator

from src.wallet.constants import MAX_MONEY_ZAT, MEMO_MAX_BYTES


class AccountResponse(BaseModel):
    spendable_zat: int = Field(description="Can be paid out now, in zatoshi")
    pending_zat: int = Field(description="Waits for confirmations, in zatoshi")
    locked: bool = Field(description="Payouts are stopped until the wallet password is entered")
    connected: bool
    synced: bool = Field(description="While false, the balance may be incomplete")
    chain_height: int
    scanned_height: int


class AddressResponse(BaseModel):
    address: str = Field(description="Testnet Unified Address of the company")
    payment_uri: str = Field(description="ZIP-321 link without an amount, show it as a QR code")


class PaymentLinkRequest(BaseModel):
    amount_zat: int = Field(gt=0, le=MAX_MONEY_ZAT, description="Amount in zatoshi")
    memo: str = Field(default="", description="Up to 512 bytes in UTF-8")

    @field_validator("memo")
    @classmethod
    def _limit_memo(cls, value: str) -> str:
        if len(value.encode()) > MEMO_MAX_BYTES:
            raise ValueError(f"memo is longer than {MEMO_MAX_BYTES} bytes")
        return value


class PaymentLinkResponse(BaseModel):
    payment_uri: str = Field(description="ZIP-321 link for one recipient")


class UnlockRequest(BaseModel):
    password: Annotated[SecretStr, Field(min_length=1, max_length=128)]
