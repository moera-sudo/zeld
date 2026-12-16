# SPDX-License-Identifier: AGPL-3.0-or-later
# Keeps amounts, addresses, memos and secrets out of logs and the journal.
import logging
import re

REDACTED = "[redacted]"

# A key is sensitive when it equals one of these words or ends with it, e.g. wallet_password
SENSITIVE_KEYS = (
    "address",
    "amount",
    "amount_zat",
    "authorization",
    "balance",
    "full_name",
    "key",
    "memo",
    "password",
    "salary",
    "secret",
    "seed",
    "token",
    "viewing_key",
)

# Zcash addresses and keys of both networks, they are masked anywhere in the text
ZCASH_STRING = re.compile(
    r"\b(?:u1|utest1|zs1|ztestsapling1|uview1|uviewtest1|uivk1|uivktest1|zxviews1|zxviewtestsapling1"
    r"|secret-extended-key-(?:main|test)1)[0-9a-z]{20,}",
    re.IGNORECASE,
)

# Attributes of every log record, everything else was passed through `extra`
STANDARD_ATTRIBUTES = {
    *logging.makeLogRecord({}).__dict__,
    "message",
    "asctime",
    "taskName",
    "color_message",
}


def is_sensitive_key(key: str) -> bool:
    key = key.lower()
    return any(key == word or key.endswith(f"_{word}") for word in SENSITIVE_KEYS)


class RedactingFormatter(logging.Formatter):
    """Adds `extra` fields as key=value and masks everything sensitive, tracebacks included."""

    def format(self, record: logging.LogRecord) -> str:
        extra = {
            key: REDACTED if is_sensitive_key(key) else value
            for key, value in record.__dict__.items()
            if key not in STANDARD_ATTRIBUTES
        }
        # The fields go to the first line, before a traceback
        first_line, *traceback = super().format(record).split("\n")
        if extra:
            first_line += " | " + " ".join(f"{key}={value}" for key, value in extra.items())
        return ZCASH_STRING.sub(REDACTED, "\n".join([first_line, *traceback]))
