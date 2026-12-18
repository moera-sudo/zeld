# SPDX-License-Identifier: AGPL-3.0-or-later
from enum import StrEnum


class ZnsBackend(StrEnum):
    MOCK = "mock"
    HTTP = "http"


class ZnsBindingStatus(StrEnum):
    # The name resolves to an address that waits for the test transfer and the code
    PENDING = "pending"
    # The name resolves to the verified payout address
    ACTIVE = "active"
    # **Important: the name now points elsewhere or nowhere, payouts of the employee are paused
    CHANGED = "changed"
