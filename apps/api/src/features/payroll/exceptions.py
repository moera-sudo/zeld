# SPDX-License-Identifier: AGPL-3.0-or-later
from src.exceptions import NotFoundError


class SalarySettingNotFoundError(NotFoundError):
    code = "salary_setting_not_found"
    message = "The salary has not been set yet"
