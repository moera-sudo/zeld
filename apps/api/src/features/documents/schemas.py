# SPDX-License-Identifier: AGPL-3.0-or-later
from datetime import date, datetime
from decimal import Decimal
from typing import Any, Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, computed_field

from src.features.documents import problems
from src.features.documents.constants import ChainCheckStatus
from src.features.payouts.constants import PayoutStatus
from src.features.team.constants import Currency
from src.problems import Problem

CHAIN_STATUS_DESCRIPTION = (
    "`match`: the memo of the transaction holds this payslip hash, `mismatch`: it holds another "
    "one, `not_a_payslip`: the memo is not a Zeld payslip memo, `transaction_unknown`: the "
    "company wallet does not know the transaction, `not_sent`: no transaction yet, "
    "`wallet_unavailable`: try again later"
)


class PayslipSummary(BaseModel):
    payout_id: UUID
    payslip_id: UUID
    employee_id: UUID
    period_start: date
    period_end: date
    fiat_amount: Decimal
    currency: Currency
    amount_zat: int
    payout_status: PayoutStatus
    txid: str | None
    sha256: str = Field(description="SHA-256 of the canonical JSON, the same hash is in the memo")


class PayslipResponse(PayslipSummary):
    canonical_json: str = Field(description="The exact bytes behind `sha256`, as UTF-8 text")
    memo: str = Field(description="Memo of the payout transaction")
    memo_consistent: bool = Field(
        description="The memo saved with the payout matches this payslip. False means the "
        "database was changed after approval"
    )


class ChainCheckResponse(BaseModel):
    status: ChainCheckStatus = Field(description=CHAIN_STATUS_DESCRIPTION)
    txid: str | None
    expected_sha256: str = Field(description="Hash of the payslip in Zeld")
    memo_sha256: str | None = Field(description="Hash found in the memo on the chain")

    @computed_field(description="What the result means and what to do, empty for a match")
    @property
    def problem(self) -> Problem | None:
        return problems.describe(self.status)


class IssueCertificateRequest(BaseModel):
    payout_id: UUID = Field(description="A confirmed salary payout of mine")


class CertificateEnvelope(BaseModel):
    """The income certificate handed to a bank. `payload` is signed as canonical JSON."""

    model_config = ConfigDict(extra="forbid")

    payload: dict[str, Any]
    algorithm: Literal["Ed25519"]
    key_id: str = Field(max_length=64)
    public_key: str = Field(max_length=128, description="Raw Ed25519 key in base64")
    sha256: str = Field(max_length=64, description="SHA-256 of the canonical JSON of `payload`")
    signature: str = Field(max_length=256, description="Ed25519 signature in base64")


class CertificateSummary(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    payout_id: UUID
    key_id: str
    sha256: str
    issued_at: datetime
    expires_at: datetime


class CertificateResponse(CertificateSummary):
    document: CertificateEnvelope = Field(
        description="Give this JSON to the bank, it checks it at POST /api/verify/certificate"
    )
