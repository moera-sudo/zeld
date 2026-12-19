# SPDX-License-Identifier: AGPL-3.0-or-later
from http import HTTPStatus

from src.exceptions import AppError, ConflictError, NotFoundError, ServiceUnavailableError
from src.features.auth.exceptions import TooManyAttemptsError
from src.problems import Resolution


class EmployeeNotFoundError(NotFoundError):
    code = "employee_not_found"
    message = "Employee not found"


class EmployeeNotActiveError(ConflictError):
    code = "employee_not_active"
    message = "Only an active employee can be paused"


class EmployeeNotPausedError(ConflictError):
    code = "employee_not_paused"
    message = "Only a paused employee can be resumed"


class EmployeeDismissedError(ConflictError):
    code = "employee_dismissed"
    message = "The employee is dismissed, restore them first"
    resolution = Resolution.ACCOUNTANT


class EmployeeNotDismissedError(ConflictError):
    code = "employee_not_dismissed"
    message = "Only a dismissed employee can be restored"


class InvalidAddressError(AppError):
    status_code = HTTPStatus.UNPROCESSABLE_ENTITY
    code = "invalid_address"
    message = "This is not a Zcash address"


class WrongNetworkError(InvalidAddressError):
    code = "wrong_network"
    message = "The address belongs to another Zcash network"


class AddressNotShieldedError(InvalidAddressError):
    code = "address_not_shielded"
    message = "A Unified Address with an Orchard receiver is required"


class AddressNotFoundError(NotFoundError):
    code = "address_not_found"
    message = "The payout address has not been added yet"


class AddressAlreadyVerifiedError(ConflictError):
    code = "address_already_verified"
    message = "This address is already confirmed"


class NoPendingCodeError(ConflictError):
    code = "no_pending_code"
    message = "There is no active code, request a new test transfer"


class WrongCodeError(AppError):
    status_code = HTTPStatus.UNPROCESSABLE_ENTITY
    code = "wrong_code"
    message = "Wrong code"


class TooManyTransfersError(TooManyAttemptsError):
    code = "too_many_transfers"
    message = "Too many test transfers, try again later"


class TestTransferFailedError(ServiceUnavailableError):
    # The reason is not shown: the state of the company wallet is not for employees
    code = "test_transfer_failed"
    message = "The test transfer cannot be sent now, contact the accountant"
    resolution = Resolution.ACCOUNTANT


class TestTransferDelayedError(ServiceUnavailableError):
    code = "test_transfer_delayed"
    message = "The company wallet is busy with other transfers, try again in a few minutes"
