# SPDX-License-Identifier: AGPL-3.0-or-later
from enum import StrEnum


class SetupStep(StrEnum):
    COMPANY = "company"
    WALLET = "wallet"
    SEED_CONFIRMATION = "seed_confirmation"
    SETTINGS = "settings"
    COMPLETED = "completed"


class ConnectionProblem(StrEnum):
    UNREACHABLE = "unreachable"
    CERTIFICATE = "certificate"
    NOT_ZELD = "not_zeld"
