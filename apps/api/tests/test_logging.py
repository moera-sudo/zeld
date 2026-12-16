# SPDX-License-Identifier: AGPL-3.0-or-later
import logging
import sys

import pytest

from src.config.logging import ConsoleFormatter
from src.utils.redaction import REDACTED, RedactingFormatter, is_sensitive_key

ADDRESS = "utest1" + "q" * 60


def _format(message: str, exc_info: object = None, **extra: object) -> str:
    record = logging.LogRecord("test", logging.INFO, "file", 1, message, None, exc_info)  # type: ignore[arg-type]
    record.__dict__.update(extra)
    return RedactingFormatter("%(message)s").format(record)


def test_sensitive_extra_is_masked() -> None:
    line = _format("Payout", payout_id="42", amount_zat=777, wallet_password="hunter2")
    assert "payout_id=42" in line
    assert "777" not in line
    assert "hunter2" not in line


def test_address_is_masked_in_message_and_traceback() -> None:
    try:
        raise ValueError(f"bad {ADDRESS}")
    except ValueError:
        line = _format(f"to {ADDRESS}", exc_info=sys.exc_info())
    assert ADDRESS not in line
    assert line.count(REDACTED) >= 2
    assert "ValueError" in line


@pytest.mark.parametrize(
    ("key", "expected"),
    [("salary", True), ("refresh_token", True), ("Password", True), ("status", False)],
)
def test_sensitive_keys(key: str, expected: bool) -> None:
    assert is_sensitive_key(key) is expected


@pytest.mark.parametrize(
    ("is_terminal", "expected"),
    [(True, "\033[31mERROR   \033[0m"), (False, "ERROR")],
)
def test_level_is_colored_only_in_terminal(
    monkeypatch: pytest.MonkeyPatch, is_terminal: bool, expected: str
) -> None:
    monkeypatch.delenv("NO_COLOR", raising=False)
    monkeypatch.setattr(sys.stdout, "isatty", lambda: is_terminal, raising=False)
    record = logging.LogRecord("test", logging.ERROR, "file", 1, "text", None, None)
    assert ConsoleFormatter("%(levelname)s").format(record) == expected
    assert record.levelname == "ERROR"
