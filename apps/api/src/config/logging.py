# SPDX-License-Identifier: AGPL-3.0-or-later
# Logging setup: one format for the application and uvicorn, secrets are masked.
import copy
import logging.config
import os
import sys

from src.config.settings import get_settings
from src.utils.redaction import RedactingFormatter

# ANSI terminal colors, the same as in uvicorn
LEVEL_COLORS = {
    "DEBUG": "\033[36m",  # cyan
    "INFO": "\033[32m",  # green
    "WARNING": "\033[33m",  # yellow
    "ERROR": "\033[31m",  # red
    "CRITICAL": "\033[1;97;41m",  # white on red
}
RESET_COLOR = "\033[0m"


class ConsoleFormatter(RedactingFormatter):
    """Colors the level name, but only in a terminal: files and Docker logs stay clean."""

    def format(self, record: logging.LogRecord) -> str:
        color = LEVEL_COLORS.get(record.levelname)
        if color and sys.stdout.isatty() and "NO_COLOR" not in os.environ:
            # Other handlers get the same record, so only a copy is changed
            record = copy.copy(record)
            record.levelname = f"{color}{record.levelname:<8}{RESET_COLOR}"
        return super().format(record)


def setup_logging() -> None:
    logging.config.dictConfig(
        {
            "version": 1,
            "disable_existing_loggers": False,
            "formatters": {
                "default": {
                    "()": ConsoleFormatter,
                    "format": "%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
                },
            },
            "handlers": {
                "console": {
                    "class": "logging.StreamHandler",
                    "formatter": "default",
                    "stream": "ext://sys.stdout",
                },
            },
            "root": {"level": get_settings().log_level, "handlers": ["console"]},
            "loggers": {
                # Uvicorn has its own handlers, without them its logs go through root
                "uvicorn": {"handlers": [], "propagate": True},
                "uvicorn.error": {"handlers": [], "propagate": True},
                "uvicorn.access": {"handlers": [], "propagate": True},
                # HTTP clients log full URLs, keep them quiet even in DEBUG
                "httpx": {"level": "WARNING"},
                "httpcore": {"level": "WARNING"},
            },
        }
    )
