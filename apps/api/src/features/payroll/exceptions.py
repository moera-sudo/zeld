# SPDX-License-Identifier: AGPL-3.0-or-later
from http import HTTPStatus

from src.exceptions import AppError, ConflictError, NotFoundError, ServiceUnavailableError
from src.problems import Resolution


class SalarySettingNotFoundError(NotFoundError):
    code = "salary_setting_not_found"
    message = "The salary has not been set yet"
    resolution = Resolution.ACCOUNTANT


class PayrollPeriodNotFoundError(NotFoundError):
    code = "payroll_period_not_found"
    message = "Payroll period not found"


class PayrollPeriodAlreadyExistsError(ConflictError):
    code = "payroll_period_already_exists"
    message = "A payroll period with these dates already exists"


class PayrollPeriodStateError(ConflictError):
    code = "payroll_period_invalid_state"
    message = "The payroll period is not in a state that allows this operation"


class PayrollPeriodHasNoPayeesError(ConflictError):
    code = "payroll_period_no_payees"
    message = (
        "No employee can be paid in this period: set salaries and make sure employees "
        "confirmed their addresses"
    )
    resolution = Resolution.ACCOUNTANT


class AmountOutOfRangeError(AppError):
    status_code = HTTPStatus.UNPROCESSABLE_ENTITY
    code = "amount_out_of_range"
    message = "The amount converted to ZEC is zero or larger than a payment allows, check it"
    resolution = Resolution.ACCOUNTANT


class ExchangeRateUnavailableError(ServiceUnavailableError):
    code = "exchange_rate_unavailable"
    message = "No fresh exchange rate of ZEC right now, try again in a minute"
