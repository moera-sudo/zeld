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
