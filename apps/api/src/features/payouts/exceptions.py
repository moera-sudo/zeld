# SPDX-License-Identifier: AGPL-3.0-or-later
from src.exceptions import ConflictError, NotFoundError
from src.problems import Resolution


class PayoutNotFoundError(NotFoundError):
    code = "payout_not_found"
    message = "Payout not found"


class PayoutFrozenError(ConflictError):
    code = "payout_frozen"
    message = "The payout may have been sent already, its data cannot be changed"


class EmployeeNotPayableError(ConflictError):
    code = "employee_not_payable"
    message = "The employee is paused or has no confirmed address"
    resolution = Resolution.ACCOUNTANT


class PayoutPausedError(EmployeeNotPayableError):
    """The payout waits for the employee and is sent later, it never fails because of this."""

    code = "payout_paused"
    message = "The payout is paused until the employee confirms the payout address"
    resolution = Resolution.EMPLOYEE


class ZnsAddressChangedPauseError(PayoutPausedError):
    code = "zns_address_changed"
    message = "The ZNS name points to a new address, payouts wait until it is confirmed"


class AddressCheckPauseError(PayoutPausedError):
    code = "address_check_pending"
    message = "The employee is changing the payout address, the payout waits for the check"


class PayoutAddressChangedError(ConflictError):
    code = "payout_address_changed"
    message = "The payout was started with another address of the employee"


class PayoutAlreadySentError(ConflictError):
    code = "payout_already_sent"
    message = "The payout has already been sent"


class PayoutOutcomeUnknownError(ConflictError):
    code = "payout_outcome_unknown"
    message = "It is not known yet whether the money has left, try again later"


class PayoutNotCancellableError(ConflictError):
    code = "payout_not_cancellable"
    message = "Only a payout that has not been sent can be cancelled"


class PayoutInFlightError(ConflictError):
    code = "payout_in_flight"
    message = "The wallet still has a transaction of this payout, it cannot be cancelled now"
    resolution = Resolution.WAIT
