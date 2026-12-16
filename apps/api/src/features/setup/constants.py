# SPDX-License-Identifier: AGPL-3.0-or-later
from enum import StrEnum

# Without 0, O, 1, I and similar characters, the code is typed by hand
SETUP_CODE_ALPHABET = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"
SETUP_CODE_GROUPS = 4
SETUP_CODE_GROUP_LENGTH = 4

MIN_CONFIRMED_WORDS = 3
MAX_PAYOUT_DAY = 28
CONNECTION_CHECK_TIMEOUT_SECONDS = 5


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
