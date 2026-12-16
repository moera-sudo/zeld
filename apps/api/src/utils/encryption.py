# SPDX-License-Identifier: AGPL-3.0-or-later
# Column types that encrypt values before they reach the database.
from decimal import Decimal
from functools import lru_cache
from typing import Any

from cryptography.fernet import Fernet, MultiFernet
from sqlalchemy import Text
from sqlalchemy.engine import Dialect
from sqlalchemy.types import TypeDecorator

from src.config.settings import get_settings


@lru_cache
def get_cipher() -> MultiFernet:
    return MultiFernet([Fernet(key) for key in get_settings().encryption_keys])


class EncryptedString(TypeDecorator[str]):
    """Text encrypted before it reaches the database. It cannot be filtered or sorted in SQL."""

    impl = Text
    cache_ok = True

    def process_bind_param(self, value: Any, dialect: Dialect) -> str | None:
        if value is None:
            return None
        return get_cipher().encrypt(self._dump(value).encode()).decode()

    def process_result_value(self, value: str | None, dialect: Dialect) -> Any:
        if value is None:
            return None
        return self._load(get_cipher().decrypt(value.encode()).decode())

    def _dump(self, value: Any) -> str:
        if not isinstance(value, str):
            raise TypeError("EncryptedString expects str")
        return value

    def _load(self, raw: str) -> Any:
        return raw


class EncryptedInteger(EncryptedString):
    """Encrypted integer, used for zatoshi amounts."""

    cache_ok = True

    def _dump(self, value: Any) -> str:
        if not isinstance(value, int) or isinstance(value, bool):
            raise TypeError("EncryptedInteger expects int")
        return str(value)

    def _load(self, raw: str) -> int:
        return int(raw)


class EncryptedDecimal(EncryptedString):
    """Encrypted decimal, used for fiat amounts. Floats are rejected to avoid rounding errors."""

    cache_ok = True

    def _dump(self, value: Any) -> str:
        if not isinstance(value, Decimal) or not value.is_finite():
            raise TypeError("EncryptedDecimal expects a finite Decimal")
        return str(value)

    def _load(self, raw: str) -> Decimal:
        return Decimal(raw)
