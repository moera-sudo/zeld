# SPDX-License-Identifier: AGPL-3.0-or-later
import uuid

import pytest

from src.features.documents import utils
from src.features.payroll.payslip import parse_payslip_memo

DIGEST = "ab" * 32


def test_payslip_memo_is_parsed() -> None:
    payslip_id = uuid.uuid4()
    parsed = parse_payslip_memo(f"zeld:payslip:v1:{payslip_id}:{DIGEST}")
    assert parsed is not None
    assert (parsed.schema_version, parsed.payslip_id, parsed.sha256) == (1, payslip_id, DIGEST)
    # Memo fields of some wallets are padded with zero bytes
    assert parse_payslip_memo(f"zeld:payslip:v1:{payslip_id}:{DIGEST.upper()}\x00\x00") == parsed


@pytest.mark.parametrize(
    "memo",
    [
        None,
        "",
        "042137",
        f"zeld:bonus:v1:{uuid.uuid4()}",
        f"zeld:payslip:v1:not-a-uuid:{DIGEST}",
        f"zeld:payslip:vx:{uuid.uuid4()}:{DIGEST}",
        f"zeld:payslip:v1:{uuid.uuid4()}:{DIGEST[:-2]}",
        f"zeld:payslip:v1:{uuid.uuid4()}:{'zz' * 32}",
        f"zeld:payslip:v1:{uuid.uuid4()}:{DIGEST}:extra",
    ],
)
def test_other_memos_are_not_payslips(memo: str | None) -> None:
    assert parse_payslip_memo(memo) is None


def test_signature_round_trip() -> None:
    private_key = utils.generate_private_key()
    public_key = utils.public_key_of(private_key)
    message = utils.canonical_json({"b": [1, "два"], "a": {"z": None, "y": "1.00"}})
    assert message == '{"a":{"y":"1.00","z":null},"b":[1,"два"]}'.encode()
    signature = utils.sign(private_key, message)
    assert utils.is_valid_signature(public_key, signature, message)
    assert not utils.is_valid_signature(public_key, signature, message + b" ")
    assert not utils.is_valid_signature(public_key, bytes(64), message)
    assert len(utils.key_id_of(public_key)) == 32


def test_strict_input() -> None:
    with pytest.raises(ValueError):
        utils.canonical_json({"amount": 0.1})
    with pytest.raises(ValueError):
        utils.b64decode("AAAA", utils.ED25519_KEY_BYTES)
    with pytest.raises(ValueError):
        utils.b64decode("not base64!", utils.ED25519_KEY_BYTES)
