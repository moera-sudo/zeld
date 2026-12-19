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
    # In the archive: cannot sign in, is not paid, the history stays
    DISMISSED = "dismissed"


class AddressStatus(StrEnum):
    # The test transfer was sent, the code has not been entered yet
    PENDING = "pending"
    # Payouts go here, an employee has at most one such address
    VERIFIED = "verified"
    # Too many wrong codes
    FAILED = "failed"
    # The employee has requested a check of another address or a new code
    REPLACED = "replaced"
