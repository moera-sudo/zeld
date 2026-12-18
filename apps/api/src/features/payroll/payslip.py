# SPDX-License-Identifier: AGPL-3.0-or-later
# Payslip document, its canonical JSON and the hash that goes into the payout memo.
import hashlib
import json
import uuid
from dataclasses import dataclass
from datetime import UTC, date, datetime
from decimal import Decimal
from typing import Annotated, Literal

from pydantic import (
    AfterValidator,
    BaseModel,
    BeforeValidator,
    ConfigDict,
    Field,
    StringConstraints,
    model_validator,
)

from src.features.team.constants import Currency
from src.wallet.constants import MAX_MONEY_ZAT, MEMO_MAX_BYTES

PAYSLIP_SCHEMA_VERSION = 1


def _reject_float(value: object) -> object:
    if isinstance(value, float):
        raise ValueError("money and rates must not be provided as floats")
    return value


def _require_aware_utc(value: datetime) -> datetime:
    if value.tzinfo is None or value.utcoffset() is None:
        raise ValueError("rate_observed_at must include a timezone")
    return value.astimezone(UTC)


FiatAmount = Annotated[
    Decimal,
    BeforeValidator(_reject_float),
    Field(gt=Decimal("0"), max_digits=18, decimal_places=2),
]
ExchangeRate = Annotated[
    Decimal,
    BeforeValidator(_reject_float),
    Field(gt=Decimal("0"), max_digits=24, decimal_places=12),
]
ZatoshiAmount = Annotated[int, Field(gt=0, le=MAX_MONEY_ZAT, strict=True)]
RateSource = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=128)]
UTCDateTime = Annotated[datetime, AfterValidator(_require_aware_utc)]


class PayslipDocument(BaseModel):
    """Schema v1. The same data always gives the same JSON and therefore the same hash."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    schema_version: Literal[1] = PAYSLIP_SCHEMA_VERSION
    payslip_id: uuid.UUID
    employee_id: uuid.UUID
    period_start: date
    period_end: date
    salary_amount: FiatAmount
    currency: Currency
    zec_amount_zatoshi: ZatoshiAmount
    rate_fiat_per_zec: ExchangeRate
    rate_observed_at: UTCDateTime
    rate_source: RateSource

    @model_validator(mode="after")
    def validate_period(self) -> PayslipDocument:
        if self.period_end < self.period_start:
            raise ValueError("period_end must not be earlier than period_start")
        return self

    def canonical_json(self) -> bytes:
        # **Important: any change of this format breaks the hashes of already paid payslips
        payload = {
            "currency": self.currency.value,
            "employee_id": str(self.employee_id),
            "payslip_id": str(self.payslip_id),
            "period_end": self.period_end.isoformat(),
            "period_start": self.period_start.isoformat(),
            "rate_fiat_per_zec": _canonical_decimal(self.rate_fiat_per_zec),
            "rate_observed_at": self.rate_observed_at.isoformat(timespec="microseconds").replace(
                "+00:00", "Z"
            ),
            "rate_source": self.rate_source,
            "salary_amount": _canonical_fiat(self.salary_amount),
            "schema_version": self.schema_version,
            "zec_amount_zatoshi": self.zec_amount_zatoshi,
        }
        return json.dumps(
            payload,
            ensure_ascii=False,
            sort_keys=True,
            separators=(",", ":"),
            allow_nan=False,
        ).encode("utf-8")


@dataclass(frozen=True)
class PayslipProof:
    document: PayslipDocument
    canonical_json: bytes
    sha256: str
    memo: str


def build_payslip_proof(document: PayslipDocument) -> PayslipProof:
    canonical = document.canonical_json()
    digest = hashlib.sha256(canonical).hexdigest()
    memo = f"zeld:payslip:v{document.schema_version}:{document.payslip_id}:{digest}"
    if len(memo.encode("utf-8")) > MEMO_MAX_BYTES:
        raise ValueError(f"payslip memo is longer than {MEMO_MAX_BYTES} bytes")
    return PayslipProof(document=document, canonical_json=canonical, sha256=digest, memo=memo)


@dataclass(frozen=True)
class PayslipMemo:
    schema_version: int
    payslip_id: uuid.UUID
    sha256: str


def parse_payslip_memo(memo: str | None) -> PayslipMemo | None:
    """Read the memo written by `build_payslip_proof`, None for any other memo."""
    parts = (memo or "").strip("\x00").split(":")
    if len(parts) != 5 or parts[:2] != ["zeld", "payslip"] or not parts[2].startswith("v"):
        return None
    try:
        version = int(parts[2][1:])
        payslip_id = uuid.UUID(parts[3])
    except ValueError:
        return None
    digest = parts[4].lower()
    if len(digest) != 64 or any(char not in "0123456789abcdef" for char in digest):
        return None
    return PayslipMemo(schema_version=version, payslip_id=payslip_id, sha256=digest)


def payslip_id_for(period_id: uuid.UUID, employee_id: uuid.UUID) -> uuid.UUID:
    """One payslip per employee and period, the id never changes for the same pair."""
    return uuid.uuid5(period_id, str(employee_id))


def _canonical_decimal(value: Decimal) -> str:
    return format(value.normalize(), "f")


def _canonical_fiat(value: Decimal) -> str:
    return format(value.quantize(Decimal("0.01")), "f")
