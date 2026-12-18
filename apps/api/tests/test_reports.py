# SPDX-License-Identifier: AGPL-3.0-or-later
from datetime import UTC, datetime

from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from src.features.team.models import Company
from tests.payroll_helpers import (
    FixedRates,
    add_paid_employee,
    as_employee,
    mine,
    pay_period,
)

MONTHLY_ZAT = 40_000_000


async def test_tax_report(
    accountant: AsyncClient, session: AsyncSession, company: Company, rates: FixedRates
) -> None:
    alice = await add_paid_employee(session, company, "alice")
    bob = await add_paid_employee(session, company, "bob")
    await pay_period(accountant)
    bonus = await accountant.post(
        "/api/bonuses",
        json={"employee_id": str(alice.employee.id), "amount": "150.00", "currency": "USD"},
    )
    await accountant.post(f"/api/bonuses/{bonus.json()['id']}/pay")
    await mine(accountant, 3)
    await accountant.post(f"/api/bonuses/{bonus.json()['id']}/pay")

    year = datetime.now(UTC).year
    report = (await accountant.get("/api/reports/taxes", params={"year": year})).json()
    assert report["rate_percent"] == "10"
    lines = {line["employee_id"]: line for line in report["lines"]}
    assert (
        lines[str(alice.employee.id)]["payout_count"],
        lines[str(alice.employee.id)]["gross_fiat"],
    ) == (2, "250.00")
    assert lines[str(alice.employee.id)]["estimated_tax"] == "25.00"
    assert lines[str(alice.employee.id)]["gross_zatoshi"] == 50_000_000
    assert lines[str(bob.employee.id)]["estimated_tax"] == "10.00"
    assert report["totals"] == [
        {"currency": "USD", "gross_fiat": "350.00", "estimated_tax": "35.00"}
    ]

    custom = await accountant.get(
        "/api/reports/taxes", params={"year": year, "rate_percent": "12.5"}
    )
    assert custom.json()["totals"][0]["estimated_tax"] == "43.75"
    empty = await accountant.get("/api/reports/taxes", params={"year": year - 1})
    assert empty.json()["lines"] == []
    assert (
        await accountant.get("/api/reports/taxes", params={"rate_percent": "101"})
    ).status_code == 422


async def test_forecast(
    accountant: AsyncClient, session: AsyncSession, company: Company, rates: FixedRates
) -> None:
    await add_paid_employee(session, company, "alice")
    bob = await add_paid_employee(session, company, "bob")

    report = (await accountant.get("/api/reports/forecast", params={"months": 3})).json()
    assert report["employees_counted"] == 2
    assert report["monthly_fiat_by_currency"] == {"USD": "200.00"}
    assert report["monthly_payroll_zatoshi"] == MONTHLY_ZAT
    assert report["committed_zatoshi"] == 0
    spendable = report["spendable_zatoshi"]
    assert spendable > 0
    assert report["months_covered"] == spendable // MONTHLY_ZAT
    assert [month["balance_after_zatoshi"] for month in report["months"]] == [
        spendable - MONTHLY_ZAT * month for month in (1, 2, 3)
    ]
    assert report["shortfall_zatoshi"] == max(MONTHLY_ZAT * 3 - spendable, 0)

    # Approved payouts are money that is already promised
    created = await accountant.post(
        "/api/payroll/periods", json={"period_start": "2026-11-01", "period_end": "2026-11-30"}
    )
    await accountant.post(f"/api/payroll/periods/{created.json()['id']}/approve")
    committed = (await accountant.get("/api/reports/forecast")).json()
    assert committed["committed_zatoshi"] >= MONTHLY_ZAT

    await accountant.post(f"/api/team/employees/{bob.employee.id}/pause")
    paused = (await accountant.get("/api/reports/forecast")).json()
    assert paused["employees_counted"] == 1

    too_long = await accountant.get("/api/reports/forecast", params={"months": 25})
    assert (too_long.status_code, too_long.json()["code"]) == (422, "invalid_report_parameter")


async def test_reports_are_for_the_accountant(
    accountant: AsyncClient, session: AsyncSession, company: Company
) -> None:
    alice = await add_paid_employee(session, company, "alice")
    await as_employee(accountant, alice)
    for url in ("/api/reports/taxes", "/api/reports/forecast"):
        assert (await accountant.get(url)).status_code == 403
