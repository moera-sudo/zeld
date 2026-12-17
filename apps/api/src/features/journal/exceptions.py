# SPDX-License-Identifier: AGPL-3.0-or-later
from http import HTTPStatus

from src.exceptions import AppError


class SensitiveDetailsError(ValueError):
    """Programming error: sensitive data was passed to the journal."""


class InvalidJournalFilterError(AppError):
    status_code = HTTPStatus.UNPROCESSABLE_ENTITY
    code = "invalid_journal_filter"
    message = "date_from must not be later than date_to"
