# SPDX-License-Identifier: AGPL-3.0-or-later
from enum import StrEnum


class VerificationStatus(StrEnum):
    # Signed by a key of this company, untouched and not expired
    VALID = "valid"
    # Correctly signed and untouched, but the expiry date has passed
    EXPIRED = "expired"
    # The signature is correct, but the key does not belong to this installation
    UNKNOWN_KEY = "unknown_key"
    # Changed after signing, a wrong signature or not a Zeld certificate at all
    INVALID = "invalid"
