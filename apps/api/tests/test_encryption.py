# SPDX-License-Identifier: AGPL-3.0-or-later
from decimal import Decimal

import pytest
from cryptography.fernet import Fernet, InvalidToken, MultiFernet
from sqlalchemy import text
from sqlalchemy.dialects import postgresql
from sqlalchemy.ext.asyncio import AsyncSession

from src.features.team.models import Employee
from src.utils import encryption
from src.utils.encryption import EncryptedDecimal, EncryptedInteger, EncryptedString
from tests.factories import create_company, create_employee

DIALECT = postgresql.dialect()


async def test_database_contains_no_plaintext(session: AsyncSession) -> None:
    employee = await create_employee(session, await create_company(session), "Secret Name")

    raw = await session.scalar(text("SELECT full_name FROM employee"))
    assert raw and "Secret" not in raw

    session.expunge_all()
    loaded = await session.get_one(Employee, employee.id)
    assert loaded.full_name == "Secret Name"


@pytest.mark.parametrize(
    ("column", "value"),
    [
        (EncryptedString(), "Имя"),
        (EncryptedInteger(), 2_100_000_000_000_000),
        (EncryptedDecimal(), Decimal("1234.50")),
        (EncryptedString(), None),
    ],
)
def test_round_trip(column: EncryptedString, value: object) -> None:
    stored = column.process_bind_param(value, DIALECT)
    assert column.process_result_value(stored, DIALECT) == value


@pytest.mark.parametrize(
    ("column", "value"),
    [
        (EncryptedDecimal(), 1.5),
        (EncryptedDecimal(), Decimal("NaN")),
        (EncryptedInteger(), True),
        (EncryptedInteger(), "5"),
        (EncryptedString(), 5),
    ],
)
def test_wrong_type_is_rejected(column: EncryptedString, value: object) -> None:
    with pytest.raises(TypeError):
        column.process_bind_param(value, DIALECT)


def test_key_rotation_keeps_old_rows_readable(monkeypatch: pytest.MonkeyPatch) -> None:
    old, new = Fernet(Fernet.generate_key()), Fernet(Fernet.generate_key())
    column = EncryptedString()

    monkeypatch.setattr(encryption, "get_cipher", lambda: MultiFernet([old]))
    stored = column.process_bind_param("value", DIALECT)

    monkeypatch.setattr(encryption, "get_cipher", lambda: MultiFernet([new, old]))
    assert column.process_result_value(stored, DIALECT) == "value"

    monkeypatch.setattr(encryption, "get_cipher", lambda: MultiFernet([new]))
    with pytest.raises(InvalidToken):
        column.process_result_value(stored, DIALECT)
