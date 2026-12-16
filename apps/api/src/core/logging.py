# SPDX-License-Identifier: AGPL-3.0-or-later
import logging
import re
import sys

REDACTED = "[redacted]"

# Keys that must never reach logs or the journal in plaintext
SENSITIVE_KEYS = frozenset(
    {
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
        "unified_address",
        "viewing_key",
    }
)

# Zcash addresses and viewing keys of both networks
_ZCASH_STRING = re.compile(
    r"\b(?:u1|utest1|zs1|ztestsapling1|uview1|uviewtest1|uivk1|uivktest1|zxviews1|zxviewtestsapling1"
    r"|secret-extended-key-(?:main|test)1)[0-9a-z]{20,}",
    re.IGNORECASE,
)
_STANDARD_ATTRS = frozenset(logging.makeLogRecord({}).__dict__) | {
    "message",
    "asctime",
    "taskName",
    "color_message",
}


def is_sensitive_key(key: str) -> bool:
    lowered = key.lower()
    return any(lowered == name or lowered.endswith(f"_{name}") for name in SENSITIVE_KEYS)


class RedactingFormatter(logging.Formatter):
    """Append `extra` fields as key=value and mask everything sensitive, tracebacks included."""

    def format(self, record: logging.LogRecord) -> str:
        line = super().format(record)
        extra = " ".join(
            f"{key}={REDACTED if is_sensitive_key(key) else value}"
            for key, value in record.__dict__.items()
            if key not in _STANDARD_ATTRS
        )
        if extra:
            head, separator, rest = line.partition("\n")
            line = f"{head} | {extra}{separator}{rest}"
        return _ZCASH_STRING.sub(REDACTED, line)


def configure_logging(level: str) -> None:
    handler = logging.StreamHandler(sys.stdout)
    handler.setFormatter(RedactingFormatter("%(asctime)s %(levelname)s %(name)s: %(message)s"))
    root = logging.getLogger()
    root.handlers = [handler]
    root.setLevel(level)
    for name in ("uvicorn", "uvicorn.error", "uvicorn.access"):
        logger = logging.getLogger(name)
        logger.handlers = []
        logger.propagate = True
    # HTTP client logs contain full URLs, keep them quiet even in DEBUG
    for name in ("httpx", "httpcore"):
        logging.getLogger(name).setLevel(logging.WARNING)
