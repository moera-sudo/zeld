# SPDX-License-Identifier: AGPL-3.0-or-later
from src.exceptions import ConflictError, NotFoundError


class PayoutNotFoundError(NotFoundError):
    code = "payout_not_found"
    message = "Payout not found"


class PayoutFrozenError(ConflictError):
    code = "payout_frozen"
    message = "The payout may have been sent already, its data cannot be changed"


class EmployeeNotPayableError(ConflictError):
    code = "employee_not_payable"
    message = "The employee is paused or has no confirmed address"


class PayoutAddressChangedError(ConflictError):
    code = "payout_address_changed"
    message = "The payout was started with another address of the employee"


class PayoutAlreadySentError(ConflictError):
    code = "payout_already_sent"
    message = "The payout has already been sent"


class PayoutOutcomeUnknownError(ConflictError):
    code = "payout_outcome_unknown"
    message = "It is not known yet whether the money has left, try again later"
