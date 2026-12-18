# SPDX-License-Identifier: AGPL-3.0-or-later
# Approved periods are paid on the payout day of the company, or earlier by the accountant.
from datetime import UTC, date, datetime
from decimal import Decimal
from types import SimpleNamespace

import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from src.features.payroll.period_service import payout_starts_at
from src.features.team.models import Company
from src.wallet.mock import MockWalletClient
from tests.payroll_helpers import (
    FixedRates,
    add_paid_employee,
    approve_period,
    process,
    run_cycles,
)


@pytest.mark.parametrize(
    ("period_end", "payout_day", "timezone", "expected"),
    [
        # The day after the end of a month
        (date(2026, 11, 30), 1, "UTC", datetime(2026, 12, 1, 9, tzinfo=UTC)),
        # The payout day is the last day of the period
        (date(2026, 11, 25), 25, "UTC", datetime(2026, 11, 25, 9, tzinfo=UTC)),
        (date(2026, 11, 30), 10, "UTC", datetime(2026, 12, 10, 9, tzinfo=UTC)),
        # Over the end of a year
        (date(2026, 12, 31), 5, "UTC", datetime(2027, 1, 5, 9, tzinfo=UTC)),
        # 09:00 in Almaty is 04:00 UTC
        (date(2026, 11, 30), 1, "Asia/Almaty", datetime(2026, 12, 1, 4, tzinfo=UTC)),
    ],
)
def test_payout_starts_on_the_first_payout_day_after_the_period(
    period_end: date, payout_day: int, timezone: str, expected: datetime
) -> None:
    period = SimpleNamespace(period_end=period_end)
    company = SimpleNamespace(payout_day=payout_day, timezone=timezone)
    assert payout_starts_at(period, company) == expected  # type: ignore[arg-type]


async def test_scheduler_waits_for_the_payout_day_and_the_accountant_may_send_earlier(
    accountant: AsyncClient,
    session: AsyncSession,
    company: Company,
    rates: FixedRates,
    poor_wallet: MockWalletClient,
) -> None:
    bob = await add_paid_employee(session, company, "bob", salary=Decimal("10.00"))
    # The period ends in the future, so its payout day has not come yet
    period_id = await approve_period(accountant, "2099-01-01", "2099-01-31")
    await run_cycles(session, poor_wallet, company)

    [period] = (await accountant.get("/api/payroll/periods")).json()
    assert period["status"] == "approved"
    assert period["payout_starts_at"].startswith("2099-02-05")
    assert (period["problem"]["code"], period["problem"]["resolution"]) == (
        "waiting_for_payout_day",
        "wait",
    )
    payouts = (await accountant.get("/api/payouts")).json()
    assert {payout["status"] for payout in payouts} == {"pending"}

    # A bonus is not held by salaries that wait for their day
    created = await accountant.post(
        "/api/bonuses",
        json={"employee_id": str(bob.employee.id), "amount": "1.00", "currency": "USD"},
    )
    paid = await accountant.post(f"/api/bonuses/{created.json()['id']}/pay")
    assert paid.json()["payout"]["status"] == "sent", paid.text

    # The accountant sends the salaries now, once the change of the bonus is confirmed
    poor_wallet.mine(10)
    body = await process(accountant, period_id)
    assert body["period"]["status"] == "processing"
    assert body["period"]["problem"] is None
