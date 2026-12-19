# SPDX-License-Identifier: AGPL-3.0-or-later
# Cancelling payouts that have not left and dismissing employees into the archive.
from decimal import Decimal

from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from src.features.team.models import Company
from src.wallet.mock import MockWalletClient
from tests.helpers import sign_in
from tests.payroll_helpers import (
    FixedRates,
    add_paid_employee,
    approve_period,
    as_accountant,
    as_employee,
    payout_of,
    process,
)


async def cancel(client: AsyncClient, payout_id: str) -> dict:
    response = await client.post(f"/api/payouts/{payout_id}/cancel")
    assert response.status_code == 200, response.text
    return response.json()


async def test_cancelling_the_top_payout_lets_the_queue_go_on(
    accountant: AsyncClient,
    session: AsyncSession,
    company: Company,
    rates: FixedRates,
    poor_wallet: MockWalletClient,
) -> None:
    # 0.25 ZEC on the account: the salary of bob does not fit and holds alice
    bob = await add_paid_employee(session, company, "bob", salary=Decimal("200.00"), priority=1)
    alice = await add_paid_employee(session, company, "alice", salary=Decimal("50.00"), priority=2)
    period_id = await approve_period(accountant, "2026-11-01", "2026-11-30")
    body = await process(accountant, period_id)
    assert payout_of(body, bob.employee.id)["error_code"] == "insufficient_funds"
    assert payout_of(body, alice.employee.id)["status"] == "pending"

    cancelled = await cancel(accountant, payout_of(body, bob.employee.id)["id"])
    assert (cancelled["status"], cancelled["problem"]["code"]) == ("cancelled", "payout_cancelled")
    body = await process(accountant, period_id)
    assert payout_of(body, alice.employee.id)["status"] == "sent"

    poor_wallet.mine(10)
    body = await process(accountant, period_id)
    assert body["period"]["status"] == "partial"
    assert body["period"]["progress"]["cancelled"] == 1
    again = await accountant.post(f"/api/payouts/{cancelled['id']}/cancel")
    assert (again.status_code, again.json()["code"]) == (409, "payout_not_cancellable")


async def test_sent_payout_cannot_be_cancelled_and_employee_cannot_cancel(
    accountant: AsyncClient,
    session: AsyncSession,
    company: Company,
    rates: FixedRates,
    poor_wallet: MockWalletClient,
) -> None:
    bob = await add_paid_employee(session, company, "bob", salary=Decimal("10.00"))
    period_id = await approve_period(accountant, "2026-11-01", "2026-11-30")
    payout = payout_of(await process(accountant, period_id), bob.employee.id)
    assert payout["status"] == "sent"
    refused = await accountant.post(f"/api/payouts/{payout['id']}/cancel")
    assert (refused.status_code, refused.json()["code"]) == (409, "payout_not_cancellable")

    await as_employee(accountant, bob)
    forbidden = await accountant.post(f"/api/payouts/{payout['id']}/cancel")
    assert forbidden.status_code == 403


async def test_cancelling_a_bonus_payout_cancels_the_bonus(
    accountant: AsyncClient,
    session: AsyncSession,
    company: Company,
    rates: FixedRates,
    poor_wallet: MockWalletClient,
) -> None:
    bob = await add_paid_employee(session, company, "bob")
    created = await accountant.post(
        "/api/bonuses",
        json={"employee_id": str(bob.employee.id), "amount": "1000.00", "currency": "USD"},
    )
    paid = (await accountant.post(f"/api/bonuses/{created.json()['id']}/pay")).json()
    assert paid["payout"]["error_code"] == "insufficient_funds"

    await cancel(accountant, paid["payout"]["id"])
    [bonus] = (await accountant.get("/api/bonuses")).json()
    assert bonus["status"] == "cancelled"


async def test_dismissal_closes_the_cabinet_and_cancels_what_has_not_left(
    accountant: AsyncClient,
    session: AsyncSession,
    company: Company,
    rates: FixedRates,
    poor_wallet: MockWalletClient,
) -> None:
    bob = await add_paid_employee(session, company, "bob", salary=Decimal("200.00"), priority=1)
    alice = await add_paid_employee(session, company, "alice", salary=Decimal("10.00"), priority=2)
    period_id = await approve_period(accountant, "2026-11-01", "2026-11-30")
    await process(accountant, period_id)
    draft = await accountant.post(
        "/api/bonuses",
        json={"employee_id": str(bob.employee.id), "amount": "5.00", "currency": "USD"},
    )
    await as_employee(accountant, bob)
    bob_token = accountant.headers["Authorization"]
    await as_accountant(accountant)

    dismissed = await accountant.post(f"/api/team/employees/{bob.employee.id}/dismiss")
    assert dismissed.status_code == 200, dismissed.text
    assert dismissed.json() | {"employee": None} == {
        "employee": None,
        "cancelled_payouts": 1,
        "payouts_in_flight": 0,
    }
    assert dismissed.json()["employee"]["status"] == "dismissed"
    [bonus] = (await accountant.get("/api/bonuses")).json()
    assert (bonus["id"], bonus["status"]) == (draft.json()["id"], "cancelled")

    # The queue goes on with alice, the period ends without bob
    body = await process(accountant, period_id)
    assert payout_of(body, alice.employee.id)["status"] == "sent"
    poor_wallet.mine(10)
    assert (await process(accountant, period_id))["period"]["status"] == "partial"

    invite = await accountant.post(f"/api/team/employees/{bob.employee.id}/invite")
    assert (invite.status_code, invite.json()["code"]) == (409, "employee_dismissed")
    created = await accountant.post(
        "/api/payroll/periods", json={"period_start": "2026-12-01", "period_end": "2026-12-31"}
    )
    preview = (await accountant.get(f"/api/payroll/periods/{created.json()['id']}/preview")).json()
    assert {line["employee_id"] for line in preview["lines"]} == {str(alice.employee.id)}

    # Signed out at once, and cannot sign in again
    old_session = await accountant.get("/api/employee/me", headers={"Authorization": bob_token})
    assert old_session.status_code == 401
    assert (await sign_in(accountant, bob.login, bob.password)).status_code == 401


async def test_restored_employee_signs_in_and_waits_paused(
    accountant: AsyncClient,
    session: AsyncSession,
    company: Company,
    rates: FixedRates,
    poor_wallet: MockWalletClient,
) -> None:
    bob = await add_paid_employee(session, company, "bob")
    url = f"/api/team/employees/{bob.employee.id}"
    not_dismissed = await accountant.post(f"{url}/restore")
    assert (not_dismissed.status_code, not_dismissed.json()["code"]) == (
        409,
        "employee_not_dismissed",
    )
    assert (await accountant.post(f"{url}/dismiss")).status_code == 200
    twice = await accountant.post(f"{url}/dismiss")
    assert (twice.status_code, twice.json()["code"]) == (409, "employee_dismissed")

    restored = await accountant.post(f"{url}/restore")
    assert restored.json()["status"] == "paused"
    assert (await sign_in(accountant, bob.login, bob.password)).status_code == 200
    assert (await accountant.post(f"{url}/dismiss")).status_code == 403


async def test_sent_payout_of_a_dismissed_employee_still_arrives(
    accountant: AsyncClient,
    session: AsyncSession,
    company: Company,
    rates: FixedRates,
    poor_wallet: MockWalletClient,
) -> None:
    bob = await add_paid_employee(session, company, "bob", salary=Decimal("10.00"))
    period_id = await approve_period(accountant, "2026-11-01", "2026-11-30")
    payout = payout_of(await process(accountant, period_id), bob.employee.id)
    assert payout["status"] == "sent"

    dismissed = await accountant.post(f"/api/team/employees/{bob.employee.id}/dismiss")
    assert dismissed.json()["payouts_in_flight"] == 1
    poor_wallet.mine(10)
    body = await process(accountant, period_id)
    assert payout_of(body, bob.employee.id)["status"] == "confirmed"
