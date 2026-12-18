# SPDX-License-Identifier: AGPL-3.0-or-later
from http import HTTPStatus

from src.exceptions import AppError


class InvalidReportParameterError(AppError):
    status_code = HTTPStatus.UNPROCESSABLE_ENTITY
    code = "invalid_report_parameter"
    message = "The report parameters are out of range"
