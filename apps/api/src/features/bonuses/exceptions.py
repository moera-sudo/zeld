# SPDX-License-Identifier: AGPL-3.0-or-later
from src.exceptions import ConflictError, NotFoundError
from src.problems import Resolution


class BonusNotFoundError(NotFoundError):
    code = "bonus_not_found"
    message = "Bonus not found"


class BonusStateError(ConflictError):
    code = "bonus_state"
    message = "This action is not possible in the current state of the bonus"


class BonusNotPayableError(ConflictError):
    code = "bonus_not_payable"
    message = "The employee must be active and have a confirmed address"
    resolution = Resolution.EMPLOYEE
