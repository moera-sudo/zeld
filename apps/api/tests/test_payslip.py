# SPDX-License-Identifier: AGPL-3.0-or-later
import hashlib
import json
import uuid
from datetime import UTC, date, datetime
from decimal import Decimal

import pytest
from pydantic import ValidationError

from src.features.payroll.payslip import PayslipDocument, build_payslip_proof
from src.features.team.constants import Currency
from src.wallet.constants import MEMO_MAX_BYTES
from src.wallet.schemas import SendRequest


def sample_payslip(**changes: object) -> PayslipDocument:
    values: dict[str, object] = {
        "payslip_id": uuid.UUID("ef9795ba-9665-4b52-851a-925d2be60f19"),
        "employee_id": uuid.UUID("2f3f8419-e8f4-4548-9272-3f48d0ed6768"),
        "period_start": date(2026, 11, 1),
        "period_end": date(2026, 11, 30),
        "salary_amount": Decimal("1250.00"),
        "currency": Currency.USD,
        "zec_amount_zatoshi": 200_000_000,
        "rate_fiat_per_zec": Decimal("625.000000000000"),
        "rate_observed_at": datetime(2026, 11, 30, 12, 0, tzinfo=UTC),
        "rate_source": "CoinGecko",
    }
    return PayslipDocument(**(values | changes))


def test_payslip_json_is_canonical_and_hash_is_sha256() -> None:
    document = sample_payslip(salary_amount=Decimal("1250.0"))
    equivalent = sample_payslip(salary_amount=Decimal("1250.00"))

    proof = build_payslip_proof(document)

    assert proof.canonical_json == build_payslip_proof(equivalent).canonical_json
    payload = json.loads(proof.canonical_json)
    assert list(payload) == sorted(payload)
    assert payload["schema_version"] == 1
    assert payload["salary_amount"] == "1250.00"
    assert payload["rate_fiat_per_zec"] == "625"
    assert proof.sha256 == hashlib.sha256(proof.canonical_json).hexdigest()


def test_payslip_memo_fits_wallet_limit_and_wallet_request() -> None:
    proof = build_payslip_proof(sample_payslip())
    request = SendRequest(
        to="utest1" + "q" * 40,
        amount_zat=proof.document.zec_amount_zatoshi,
        memo=proof.memo,
        idempotency_key=f"payslip:{proof.document.payslip_id}",
    )

    assert len(request.memo.encode("utf-8")) <= MEMO_MAX_BYTES
    assert request.memo == (
        f"zeld:payslip:v1:{proof.document.payslip_id}:{proof.sha256}"
    )


def test_payslip_rejects_float_money_and_rates() -> None:
    with pytest.raises(ValidationError):
        sample_payslip(salary_amount=1250.0)
    with pytest.raises(ValidationError):
        sample_payslip(rate_fiat_per_zec=625.0)

