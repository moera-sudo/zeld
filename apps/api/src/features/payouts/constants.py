# SPDX-License-Identifier: AGPL-3.0-or-later
from enum import StrEnum


class PayoutKind(StrEnum):
    SALARY = "salary"
    BONUS = "bonus"


class PayoutStatus(StrEnum):
    # Can be sent. After a temporary refusal error_code tells the reason, e.g. insufficient_funds
    PENDING = "pending"
    # The wallet is being called right now
    SENDING = "sending"
    # The money may have left. Never sent again until the wallet tells what has happened
    UNKNOWN = "unknown"
    # The transaction is on the network and waits for confirmations
    SENT = "sent"
    CONFIRMED = "confirmed"
    # The wallet has refused for good, a person has to look at error_code
    FAILED = "failed"
    # Stopped by the accountant before any money left, never sent. error_code tells why
    CANCELLED = "cancelled"


class CancelReason(StrEnum):
    # error_code of a cancelled payout
    BY_ACCOUNTANT = "payout_cancelled"
    EMPLOYEE_DISMISSED = "employee_dismissed"
