# SPDX-License-Identifier: AGPL-3.0-or-later
# Plain explanations of why money does not move, shared by payouts, periods and the account.
from src.problems import Problem, ProblemText, Resolution, explain

# **Important: these texts reach the browser, they never contain amounts, addresses or names
_PROBLEMS: dict[str, ProblemText] = {
    "insufficient_funds": ProblemText(
        "Not enough money on the company account. Top it up, the payouts continue on their own.",
        Resolution.TOP_UP,
    ),
    "funds_pending": ProblemText(
        "The money is there, but part of it waits for network confirmations. "
        "The payouts continue in a few minutes.",
        Resolution.WAIT,
    ),
    "wallet_locked": ProblemText(
        "The wallet is locked, for example after a restart of the server. "
        "Unlock it with the wallet password to send payouts.",
        Resolution.UNLOCK_WALLET,
    ),
    "wallet_syncing": ProblemText(
        "The wallet is catching up with the Zcash network. The payouts continue when it is done.",
        Resolution.WAIT,
    ),
    "network_unreachable": ProblemText(
        "The wallet cannot reach the Zcash network. Check the internet connection of the server, "
        "the payouts continue when it is back.",
        Resolution.CHECK_SERVER,
    ),
    "wallet_unavailable": ProblemText(
        "The wallet service does not answer. The server administrator should run zeld status.",
        Resolution.CHECK_SERVER,
    ),
    "wallet_timeout": ProblemText(
        "The wallet did not answer in time. Zeld asks it again, nothing is paid twice.",
        Resolution.WAIT,
    ),
    "wallet_protocol_error": ProblemText(
        "The wallet gave an unexpected answer. The server administrator should check zeld logs.",
        Resolution.CHECK_SERVER,
    ),
    "wallet_error": ProblemText(
        "The wallet reported an error. The server administrator should check zeld logs.",
        Resolution.CHECK_SERVER,
    ),
    "wallet_not_initialized": ProblemText(
        "The company wallet is not created yet. Finish the setup.",
        Resolution.ACCOUNTANT,
    ),
    "wallet_account_not_found": ProblemText(
        "The wallet does not know the company account. The server administrator should check "
        "that the right wallet backup is restored.",
        Resolution.CHECK_SERVER,
    ),
    "wallet_record_missing": ProblemText(
        "The wallet lost the record of a sent payout, for example after restoring an old backup. "
        "It is not sent again. The server administrator should check zeld logs.",
        Resolution.CHECK_SERVER,
    ),
    "idempotency_conflict": ProblemText(
        "The wallet already has another payment with this number, so nothing was sent. "
        "The server administrator should check zeld logs.",
        Resolution.CHECK_SERVER,
    ),
    "transaction_expired": ProblemText(
        "The transaction was not included in a block in time and expired, no money was spent. "
        "Zeld sends it again on its own.",
        Resolution.WAIT,
    ),
    "salaries_first": ProblemText(
        "Salaries of an approved period are paid first, the bonus follows them.",
        Resolution.WAIT,
    ),
    "payout_paused": ProblemText(
        "The employee has no confirmed payout address yet. The payout waits until they confirm it.",
        Resolution.EMPLOYEE,
    ),
    "address_check_pending": ProblemText(
        "The employee is changing the payout address. The payout waits for the check.",
        Resolution.EMPLOYEE,
    ),
    "zns_address_changed": ProblemText(
        "The ZNS name of the employee points to a new address. The payout waits until the "
        "employee confirms it.",
        Resolution.EMPLOYEE,
    ),
    "employee_not_payable": ProblemText(
        "The employee is paused or has no confirmed address. Check the employee, then retry.",
        Resolution.ACCOUNTANT,
    ),
    "payout_address_changed": ProblemText(
        "The payout was started with another address of the employee. Check it, then retry.",
        Resolution.ACCOUNTANT,
    ),
    "invalid_recipient": ProblemText(
        "The wallet refused the address of the employee. Ask them to add a new address.",
        Resolution.EMPLOYEE,
    ),
    "payout_cancelled": ProblemText(
        "The payout was cancelled by the accountant, no money was sent. Pay a bonus if needed.",
        Resolution.ACCOUNTANT,
    ),
    "employee_dismissed": ProblemText(
        "The payout was cancelled because the employee was dismissed, no money was sent.",
        Resolution.ACCOUNTANT,
    ),
}


_UNKNOWN = ProblemText(
    "Something went wrong with this payout. The server administrator should check zeld logs.",
    Resolution.CHECK_SERVER,
)

# What the employee sees: only what they can do, the money troubles of the company stay inside
_EMPLOYEE_TEXTS: dict[str, ProblemText] = {
    "payout_paused": ProblemText(
        "Confirm your payout address in the cabinet, the payout is sent right after that.",
        Resolution.EMPLOYEE,
    ),
    "address_check_pending": ProblemText(
        "Enter the code from the test transfer to confirm your new address, the payout waits.",
        Resolution.EMPLOYEE,
    ),
    "zns_address_changed": ProblemText(
        "Your ZNS name points to a new address. Confirm it in the cabinet, the payout waits.",
        Resolution.EMPLOYEE,
    ),
    "invalid_recipient": ProblemText(
        "Your payout address was refused. Add a new address in the cabinet.",
        Resolution.EMPLOYEE,
    ),
    "payout_cancelled": ProblemText(
        "The accountant cancelled this payout, no money was sent. Ask the accountant.",
        Resolution.ACCOUNTANT,
    ),
}
_EMPLOYEE_WAIT = ProblemText(
    "The payout is on its way, nothing to do. It may take a while.", Resolution.WAIT
)
_EMPLOYEE_FAILED = ProblemText(
    "The payout did not go through. Ask the accountant.", Resolution.ACCOUNTANT
)


def describe(code: str | None) -> Problem | None:
    """The explanation for the accountant, None for no code. Unknown codes are still explained."""
    return explain(_PROBLEMS, code, _UNKNOWN)


def describe_for_employee(code: str | None, *, failed: bool) -> Problem | None:
    """The explanation for the employee: what they can do, or that they only wait."""
    fallback = _EMPLOYEE_FAILED if failed else _EMPLOYEE_WAIT
    return explain(_EMPLOYEE_TEXTS, code, fallback)


def known_codes() -> frozenset[str]:
    return frozenset(_PROBLEMS)
