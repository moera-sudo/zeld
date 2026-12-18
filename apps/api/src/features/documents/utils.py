# SPDX-License-Identifier: AGPL-3.0-or-later
# Canonical JSON and Ed25519 signatures of documents, built only on the `cryptography` library.
import base64
import binascii
import hashlib
import json
from typing import Any

from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey, Ed25519PublicKey

ED25519_KEY_BYTES = 32
ED25519_SIGNATURE_BYTES = 64


def canonical_json(payload: Any) -> bytes:
    """Sorted keys, no spaces, UTF-8. The same data always gives the same bytes.

    Floats are refused: money and rates are strings, counters are integers.
    """
    _reject_floats(payload)
    return json.dumps(
        payload, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False
    ).encode("utf-8")


def sha256_hex(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def b64encode(data: bytes) -> str:
    return base64.b64encode(data).decode("ascii")


def b64decode(text: str, expected_length: int) -> bytes:
    """Strict base64, raises ValueError on anything else or on a wrong length."""
    try:
        data = base64.b64decode(text.encode("ascii"), validate=True)
    except (binascii.Error, UnicodeEncodeError) as exc:
        raise ValueError("invalid base64") from exc
    if len(data) != expected_length:
        raise ValueError("unexpected length")
    return data


def generate_private_key() -> bytes:
    return Ed25519PrivateKey.generate().private_bytes_raw()


def public_key_of(private_key: bytes) -> bytes:
    return Ed25519PrivateKey.from_private_bytes(private_key).public_key().public_bytes_raw()


def key_id_of(public_key: bytes) -> str:
    """Short fingerprint that names a key in documents, the first 16 bytes of its SHA-256."""
    return sha256_hex(public_key)[:32]


def sign(private_key: bytes, message: bytes) -> bytes:
    return Ed25519PrivateKey.from_private_bytes(private_key).sign(message)


def is_valid_signature(public_key: bytes, signature: bytes, message: bytes) -> bool:
    try:
        Ed25519PublicKey.from_public_bytes(public_key).verify(signature, message)
    except InvalidSignature, ValueError:
        return False
    return True


def _reject_floats(value: Any) -> None:
    if isinstance(value, float):
        raise ValueError("floats are not allowed in signed documents")
    if isinstance(value, dict):
        for nested in value.values():
            _reject_floats(nested)
    elif isinstance(value, list | tuple):
        for nested in value:
            _reject_floats(nested)
