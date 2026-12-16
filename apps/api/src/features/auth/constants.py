# SPDX-License-Identifier: AGPL-3.0-or-later
from datetime import timedelta
from enum import StrEnum

ACCESS_TOKEN_TTL = timedelta(minutes=15)
REFRESH_TOKEN_TTL = timedelta(days=7)
# How long a typed password allows sensitive actions, e.g. payroll approval
RECENT_PASSWORD_TTL = timedelta(minutes=5)
# Two browser tabs may refresh at the same moment, that is not a theft
REFRESH_RACE_WINDOW = timedelta(seconds=10)

MAX_FAILED_ATTEMPTS = 5
LOCK_STEP = timedelta(minutes=1)
MAX_LOCK = timedelta(minutes=15)

REFRESH_COOKIE = "zeld_refresh"
REFRESH_COOKIE_PATH = "/api/auth"

JWT_ALGORITHM = "HS256"


class Role(StrEnum):
    ACCOUNTANT = "accountant"
    EMPLOYEE = "employee"
