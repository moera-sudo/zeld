# SPDX-License-Identifier: AGPL-3.0-or-later
from enum import StrEnum

CERTIFICATE_TYPE = "zeld.income_certificate"
CERTIFICATE_SCHEMA_VERSION = 1
SIGNATURE_ALGORITHM = "Ed25519"


class ChainCheckStatus(StrEnum):
    # The memo of the transaction holds exactly the hash of the payslip
    MATCH = "match"
    # The memo holds another hash or another payslip
    MISMATCH = "mismatch"
    # The memo is not a Zeld payslip memo
    NOT_A_PAYSLIP = "not_a_payslip"
    # The wallet of this installation does not know the transaction
    TRANSACTION_UNKNOWN = "transaction_unknown"
    # The payout has no transaction yet
    NOT_SENT = "not_sent"
    # The wallet cannot be asked right now, try again later
    WALLET_UNAVAILABLE = "wallet_unavailable"
