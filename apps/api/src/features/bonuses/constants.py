# SPDX-License-Identifier: AGPL-3.0-or-later
from enum import StrEnum


class BonusStatus(StrEnum):
    # Can be changed or cancelled
    DRAFT = "draft"
    # The payout is prepared with a frozen amount, rate and address
    APPROVED = "approved"
    CANCELLED = "cancelled"
