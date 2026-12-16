# SPDX-License-Identifier: AGPL-3.0-or-later
from src.exceptions import ConflictError, NotFoundError


class EmployeeNotFoundError(NotFoundError):
    code = "employee_not_found"
    message = "Employee not found"


class EmployeeNotActiveError(ConflictError):
    code = "employee_not_active"
    message = "Only an active employee can be paused"


class EmployeeNotPausedError(ConflictError):
    code = "employee_not_paused"
    message = "Only a paused employee can be resumed"
