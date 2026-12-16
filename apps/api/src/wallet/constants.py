# SPDX-License-Identifier: AGPL-3.0-or-later
from enum import StrEnum

# ZIP 302 memo size
MEMO_MAX_BYTES = 512
# Bonus keys and salary keys are far shorter, the limit protects the wallet storage
IDEMPOTENCY_KEY_MAX_LENGTH = 200
MAX_MONEY_ZAT = 21_000_000 * 100_000_000


class SendState(StrEnum):
    # The wallet has reserved the key, the transaction may or may not be on the network
    CREATING = "creating"
    BROADCAST = "broadcast"
    MINED = "mined"
    # Proven dead: the expiry height and a safety margin have passed without the transaction
    EXPIRED = "expired"
