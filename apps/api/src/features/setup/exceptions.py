# SPDX-License-Identifier: AGPL-3.0-or-later
from http import HTTPStatus

from src.core.exceptions import AppError, ConflictError, ForbiddenError


class SetupCompletedError(ConflictError):
    code = "setup_completed"
    message = "The setup has already been completed"


class WrongSetupStepError(ConflictError):
    code = "wrong_setup_step"
    message = "This step is not available now, check the setup status"


class WrongSetupCodeError(ForbiddenError):
    code = "wrong_setup_code"
    message = "Wrong setup code, take the latest one from the server console"


class SamePasswordError(AppError):
    status_code = HTTPStatus.UNPROCESSABLE_ENTITY
    code = "same_password"
    message = "The wallet password must differ from the login password"


class InsecureUrlError(AppError):
    status_code = HTTPStatus.UNPROCESSABLE_ENTITY
    code = "insecure_url"
    message = "HTTPS is required in production"
