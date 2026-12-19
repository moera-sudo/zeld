# SPDX-License-Identifier: AGPL-3.0-or-later
# The payroll sheet of the audit package as an Excel workbook, one row per payout.
from dataclasses import dataclass
from decimal import Decimal
from zoneinfo import ZoneInfo

from src.features.payouts.constants import PayoutStatus
from src.features.payouts.models import Payout
from src.features.payroll.models import PayrollPeriod
from src.features.payroll.period_service import ZATOSHI_PER_ZEC
from src.utils.xlsx import Badge, Column, Format, Sheet, Tone, Value, build_workbook

STATUS_LOOKS = {
    PayoutStatus.PENDING: Badge("Waiting", Tone.WARNING),
    PayoutStatus.SENDING: Badge("Sending", Tone.NEUTRAL),
    PayoutStatus.UNKNOWN: Badge("Checking", Tone.WARNING),
    PayoutStatus.SENT: Badge("Sent", Tone.NEUTRAL),
    PayoutStatus.CONFIRMED: Badge("Confirmed", Tone.SUCCESS),
    PayoutStatus.FAILED: Badge("Failed", Tone.DANGER),
    PayoutStatus.CANCELLED: Badge("Cancelled", Tone.NEUTRAL),
}
CHAIN_LOOKS = {
    "match": Badge("Match", Tone.SUCCESS),
    "mismatch": Badge("Mismatch", Tone.DANGER),
    "not_a_payslip": Badge("Not a payslip", Tone.DANGER),
    "transaction_unknown": Badge("Unknown tx", Tone.WARNING),
    "not_sent": Badge("Not sent", Tone.NEUTRAL),
    "not_checked": Badge("Not checked", Tone.NEUTRAL),
}


@dataclass(frozen=True)
class PayrollLine:
    payout: Payout
    employee_name: str
    payslip_id: str
    payslip_sha256: str
    payslip_file: str
    chain_check: str


def build_payroll_workbook(period: PayrollPeriod, lines: list[PayrollLine], timezone: str) -> bytes:
    """Readable columns first, the values an auditor matches by hand at the end."""
    zone = ZoneInfo(timezone)
    currencies = {line.payout.currency.value for line in lines}
    rows = [_row(line, zone) for line in lines]
    sheet = Sheet(
        name="Payroll",
        title=f"Payroll {period.period_start:%b %d, %Y} to {period.period_end:%b %d, %Y}",
        notes=[
            # No export time here: the same period gives the same package and checksums
            f"Period status: {period.status.value.replace('_', ' ')} · {len(lines)} payouts · "
            f"times in {timezone}",
            "Amounts and rates are frozen when a payout is prepared. Chain check compares the "
            "memo of the transaction with the payslip hash.",
        ],
        columns=[
            Column("Priority", 10, Format.INTEGER),
            Column("Employee", 26),
            Column("Status", 14),
            # Salaries in different currencies must not be added up
            Column("Salary", 14, Format.MONEY, total=len(currencies) == 1),
            Column("Currency", 11),
            Column("Amount, ZEC", 16, Format.ZEC, total=True),
            Column("Network fee, ZEC", 17, Format.ZEC, total=True),
            Column("Rate per ZEC", 15, Format.MONEY),
            Column("Rate time", 18, Format.DATETIME),
            Column("Rate source", 18),
            Column("Chain check", 15),
            Column("Transaction ID", 40, Format.CODE),
            Column("Payslip file", 32, Format.CODE),
            Column("Payslip SHA-256", 40, Format.CODE),
            Column("Amount, zatoshi", 16, Format.INTEGER),
            Column("Payslip ID", 38, Format.CODE),
            Column("Payout ID", 38, Format.CODE),
            Column("Employee ID", 38, Format.CODE),
        ],
        rows=rows,
        frozen_columns=2,
    )
    return build_workbook([sheet])


def _row(line: PayrollLine, zone: ZoneInfo) -> list[Value]:
    payout = line.payout
    observed = payout.rate_observed_at.astimezone(zone) if payout.rate_observed_at else None
    return [
        payout.priority,
        line.employee_name,
        STATUS_LOOKS.get(payout.status, Badge(payout.status.value, Tone.NEUTRAL)),
        payout.fiat_amount,
        payout.currency.value,
        _zec(payout.amount_zat),
        _zec(payout.network_fee_zat or 0),
        payout.rate,
        observed,
        payout.rate_source,
        CHAIN_LOOKS.get(line.chain_check, Badge(line.chain_check, Tone.NEUTRAL)),
        payout.txid or "",
        line.payslip_file,
        line.payslip_sha256,
        payout.amount_zat,
        line.payslip_id,
        str(payout.id),
        str(payout.employee_id),
    ]


def _zec(zatoshi: int) -> Decimal:
    return Decimal(zatoshi) / ZATOSHI_PER_ZEC
