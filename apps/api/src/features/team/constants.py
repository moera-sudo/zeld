# SPDX-License-Identifier: AGPL-3.0-or-later
from enum import StrEnum


class Currency(StrEnum):
    USD = "USD"
    KZT = "KZT"


class EmployeeStatus(StrEnum):
    INVITED = "invited"
    PENDING_VERIFICATION = "pending_verification"
    ACTIVE = "active"
    PAUSED = "paused"
