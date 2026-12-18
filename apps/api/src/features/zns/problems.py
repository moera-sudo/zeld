# SPDX-License-Identifier: AGPL-3.0-or-later
# Plain explanations of ZNS binding states for the employee and the accountant.
from src.features.zns.constants import ZnsBindingStatus
from src.problems import Problem, ProblemText, Resolution, explain

_EMPLOYEE_TEXTS: dict[str, ProblemText] = {
    ZnsBindingStatus.PENDING: ProblemText(
        "A test transfer with a code was sent to the address of your name, enter the code "
        "from its memo to receive payouts",
        Resolution.EMPLOYEE,
    ),
    ZnsBindingStatus.CHANGED: ProblemText(
        "Your name now points to another address or nowhere, payouts are paused. Link the "
        "name again and confirm the new address with the code from the test transfer",
        Resolution.EMPLOYEE,
    ),
}

_ACCOUNTANT_TEXTS: dict[str, ProblemText] = {
    ZnsBindingStatus.PENDING: ProblemText(
        "The employee has not confirmed the address of the name yet, their payouts wait",
        Resolution.EMPLOYEE,
    ),
    ZnsBindingStatus.CHANGED: ProblemText(
        "The name of the employee points to another address now, their payouts are paused "
        "until the employee confirms the new address",
        Resolution.EMPLOYEE,
    ),
}

_UNKNOWN = ProblemText("The name needs attention, ask the administrator", Resolution.CHECK_SERVER)


def describe_for_employee(status: ZnsBindingStatus) -> Problem | None:
    if status is ZnsBindingStatus.ACTIVE:
        return None
    return explain(_EMPLOYEE_TEXTS, status.value, _UNKNOWN)


def describe_for_accountant(status: ZnsBindingStatus) -> Problem | None:
    if status is ZnsBindingStatus.ACTIVE:
        return None
    return explain(_ACCOUNTANT_TEXTS, status.value, _UNKNOWN)
