# SPDX-License-Identifier: AGPL-3.0-or-later
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from src.features.payouts.problems import describe, known_codes
from src.features.team.models import Company
from src.problems import Resolution
from src.wallet.exceptions import WALLET_ERRORS
from src.wallet.mock import MockFault, MockWalletClient
from tests.payroll_helpers import (
    FixedRates,
    add_paid_employee,
    approve_period,
    as_employee,
    run_cycles,
)


async def test_period_payout_and_account_explain_missing_money(
    accountant: AsyncClient,
    session: AsyncSession,
    company: Company,
    rates: FixedRates,
    poor_wallet: MockWalletClient,
) -> None:
    await add_paid_employee(session, company, "alice", priority=1)
    bob = await add_paid_employee(session, company, "bob", priority=2)
    period_id = await approve_period(accountant, "2026-11-01", "2026-11-30")
    await run_cycles(session, poor_wallet, company)

    [period] = (await accountant.get("/api/payroll/periods")).json()
    assert period["id"] == period_id
    assert period["progress"] == {
        "total": 2,
        "confirmed": 1,
        "in_progress": 0,
        "waiting": 1,
        "failed": 0,
        "cancelled": 0,
    }
    assert (period["problem"]["code"], period["problem"]["resolution"]) == (
        "insufficient_funds",
        "top_up",
    )

    payouts = (await accountant.get("/api/payouts")).json()
    waiting = next(item for item in payouts if item["employee_id"] == str(bob.employee.id))
    assert waiting["problem"]["resolution"] == "top_up"
    assert all(item["problem"] is None for item in payouts if item["status"] == "confirmed")

    health = (await accountant.get("/api/account/health")).json()
    assert health["ok"] is False
    assert [problem["code"] for problem in health["problems"]] == ["insufficient_funds"]
    assert health["waiting_payouts"] == 1
    assert health["shortfall_zat"] > 0
    assert health["waiting_payouts_zat"] > health["shortfall_zat"] - 1

    poor_wallet.deposit(50_000_000)
    poor_wallet.mine(10)
    await run_cycles(session, poor_wallet, company)
    [period] = (await accountant.get("/api/payroll/periods")).json()
    assert (period["status"], period["problem"]) == ("completed", None)
    assert (await accountant.get("/api/account/health")).json()["ok"] is True


async def test_account_health_explains_the_wallet(accountant: AsyncClient) -> None:
    healthy = (await accountant.get("/api/account/health")).json()
    assert (healthy["ok"], healthy["problems"], healthy["shortfall_zat"]) == (True, [], 0)

    await accountant.post("/api/account/lock")
    locked = (await accountant.get("/api/account/health")).json()
    assert [(item["code"], item["resolution"]) for item in locked["problems"]] == [
        ("wallet_locked", "unlock_wallet")
    ]

    # The wallet service is down: still 200, the reason is in the list
    await accountant.post("/api/dev/wallet/faults", json={"fault": MockFault.UNAVAILABLE.value})
    response = await accountant.get("/api/account/health")
    assert response.status_code == 200
    down = response.json()
    assert down["wallet_reachable"] is False and down["spendable_zat"] is None
    assert down["problems"][0]["code"] == "wallet_unavailable"
    assert down["problems"][0]["resolution"] == "check_server"


async def test_every_wallet_error_has_a_plain_explanation() -> None:
    for code in WALLET_ERRORS:
        problem = describe(code)
        assert problem is not None and problem.message
    assert describe(None) is None
    assert describe("something_new").resolution is Resolution.CHECK_SERVER
    assert "salaries_first" in known_codes()


async def test_employee_sees_a_waiting_payout_without_company_details(
    accountant: AsyncClient,
    session: AsyncSession,
    company: Company,
    rates: FixedRates,
    poor_wallet: MockWalletClient,
) -> None:
    await add_paid_employee(session, company, "alice", priority=1)
    bob = await add_paid_employee(session, company, "bob", priority=2)
    await approve_period(accountant, "2026-11-01", "2026-11-30")
    await run_cycles(session, poor_wallet, company)

    await as_employee(accountant, bob)
    [payout] = (await accountant.get("/api/employee/payouts")).json()
    assert payout["status"] == "pending"
    # **Important: the employee learns only that the payout waits, not that the company is short
    assert payout["problem"]["resolution"] == "wait"
    assert "fund" not in payout["problem"]["message"].lower()
    assert "error_code" not in payout
