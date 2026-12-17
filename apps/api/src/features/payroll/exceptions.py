# SPDX-License-Identifier: AGPL-3.0-or-later
from src.exceptions import ConflictError, NotFoundError, ServiceUnavailableError


class SalarySettingNotFoundError(NotFoundError):
    code = "salary_setting_not_found"
    message = "The salary has not been set yet"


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
    message = "The payroll period has no payable employees"


class PayrollPreviewUnavailableError(ServiceUnavailableError):
    code = "payroll_preview_unavailable"
    message = "The payroll preview could not be calculated"


class ExchangeRateUnavailableError(ServiceUnavailableError):
    code = "exchange_rate_unavailable"
    message = "No sufficiently recent exchange rate is available"
