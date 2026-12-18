# SPDX-License-Identifier: AGPL-3.0-or-later
from datetime import timedelta
from http import HTTPStatus

from src.exceptions import AppError, ConflictError, ForbiddenError, UnauthorizedError
from src.problems import Resolution


class InvalidCredentialsError(UnauthorizedError):
    code = "invalid_credentials"
    message = "Wrong login or password"


class WrongPasswordError(ForbiddenError):
    # 403 and not 401, so the interface does not treat it as the end of the session
    code = "wrong_password"
    message = "Wrong password"


class SessionExpiredError(UnauthorizedError):
    code = "session_expired"
    message = "The session has expired, sign in again"


class TooManyAttemptsError(AppError):
    status_code = HTTPStatus.TOO_MANY_REQUESTS
    code = "too_many_attempts"
    message = "Too many failed attempts, try again later"
    resolution = Resolution.WAIT

    def __init__(self, retry_after: timedelta = timedelta(minutes=1)) -> None:
        super().__init__()
        self.headers = {"Retry-After": str(max(1, int(retry_after.total_seconds())))}


class AccountantOnlyError(ForbiddenError):
    code = "accountant_only"
    message = "Only the accountant can do this"


class EmployeeOnlyError(ForbiddenError):
    code = "employee_only"
    message = "Only an employee can do this"


class PasswordConfirmationRequiredError(ForbiddenError):
    code = "password_confirmation_required"
    message = "Confirm your password to continue"


class LoginTakenError(ConflictError):
    code = "login_taken"
    message = "This login is already used"
