# SPDX-License-Identifier: AGPL-3.0-or-later
from enum import StrEnum


class NotificationEvent(StrEnum):
    TEST = "test"
    PERIOD_APPROVED = "period_approved"
    PERIOD_COMPLETED = "period_completed"
    PERIOD_PARTIAL = "period_partial"
    PERIOD_WAITS_FOR_FUNDS = "period_waits_for_funds"
    PAYOUTS_PAUSED = "payouts_paused"
    ZNS_ADDRESS_CHANGED = "zns_address_changed"
    BONUS_SENT = "bonus_sent"


# **Important: texts leave the server, so they never contain amounts, addresses or names
MESSAGES: dict[NotificationEvent, str] = {
    NotificationEvent.TEST: "Zeld: notifications work.",
    NotificationEvent.PERIOD_APPROVED: "Zeld: payroll period {period} approved, {count} payouts.",
    NotificationEvent.PERIOD_COMPLETED: "Zeld: payroll period {period} is fully paid.",
    NotificationEvent.PERIOD_PARTIAL: (
        "Zeld: payroll period {period} finished with failed payouts, please check Zeld."
    ),
    NotificationEvent.PERIOD_WAITS_FOR_FUNDS: (
        "Zeld: payroll period {period} waits for funds, top up the company account."
    ),
    NotificationEvent.PAYOUTS_PAUSED: (
        "Zeld: {count} payouts of period {period} wait for employees to confirm their addresses."
    ),
    NotificationEvent.ZNS_ADDRESS_CHANGED: (
        "Zeld: the ZNS name of {count} employee(s) points to a new address. "
        "Their payouts are paused until the new address is confirmed."
    ),
    NotificationEvent.BONUS_SENT: "Zeld: a bonus payout was sent.",
}
