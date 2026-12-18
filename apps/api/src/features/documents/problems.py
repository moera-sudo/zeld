# SPDX-License-Identifier: AGPL-3.0-or-later
# Plain explanations of chain check results that are not a match.
from src.features.documents.constants import ChainCheckStatus
from src.problems import Problem, ProblemText, Resolution, explain

_TEXTS: dict[str, ProblemText] = {
    ChainCheckStatus.MISMATCH: ProblemText(
        "The memo on the chain holds another hash, the payslip in Zeld was changed after the "
        "payout. Tell the administrator, the database may have been tampered with",
        Resolution.CHECK_SERVER,
    ),
    ChainCheckStatus.NOT_A_PAYSLIP: ProblemText(
        "The memo of the transaction is not a Zeld payslip, the payout record points to a "
        "wrong transaction. Tell the administrator",
        Resolution.CHECK_SERVER,
    ),
    ChainCheckStatus.TRANSACTION_UNKNOWN: ProblemText(
        "The wallet has not seen this transaction yet, it may still be syncing. Try again in "
        "a few minutes",
        Resolution.WAIT,
    ),
    ChainCheckStatus.NOT_SENT: ProblemText(
        "The payout has no transaction yet, check again after it is sent", Resolution.WAIT
    ),
    ChainCheckStatus.WALLET_UNAVAILABLE: ProblemText(
        "The wallet cannot be asked right now, try again in a minute", Resolution.WAIT
    ),
}

_UNKNOWN = ProblemText("The check gave an unexpected result, try again later", Resolution.WAIT)


def describe(status: ChainCheckStatus) -> Problem | None:
    if status is ChainCheckStatus.MATCH:
        return None
    return explain(_TEXTS, status.value, _UNKNOWN)
