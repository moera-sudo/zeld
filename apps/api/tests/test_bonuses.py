# SPDX-License-Identifier: AGPL-3.0-or-later
from httpx import AsyncClient
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from src.features.team.models import Company
from src.wallet.schemas import SendRequest
from tests.payroll_helpers import (
    FixedRates,
    RecordingNotifier,
    add_paid_employee,
    as_employee,
    mine,
)


async def create(client: AsyncClient, employee_id: object, amount: object = "150.00") -> dict:
    response = await client.post(
        "/api/bonuses",
        json={
            "employee_id": str(employee_id),
            "amount": amount,
            "currency": "USD",
            "reason": "Release of version 1",
        },
    )
    assert response.status_code == 201, response.text
    return response.json()


async def test_bonus_is_paid_once(
    accountant: AsyncClient,
    session: AsyncSession,
    company: Company,
    rates: FixedRates,
    notifier: RecordingNotifier,
    transfers: list[SendRequest],
) -> None:
    alice = await add_paid_employee(session, company, "alice")
    bonus = await create(accountant, alice.employee.id)
    assert (bonus["status"], bonus["payout_id"]) == ("draft", None)
    assert transfers == []

    paid = await accountant.post(f"/api/bonuses/{bonus['id']}/pay")
    assert paid.status_code == 200, paid.text
    body = paid.json()
    assert body["bonus"]["status"] == "approved"
    payout = body["payout"]
    assert (payout["kind"], payout["status"], payout["amount_zat"]) == ("bonus", "sent", 30_000_000)
    assert payout["id"] == body["bonus"]["payout_id"]
    [request] = transfers
    assert request.idempotency_key == f"bonus:{bonus['id']}"
    assert request.memo == f"zeld:bonus:v1:{bonus['id']}"
    assert request.to == alice.address

    # A double click and a later call give the same payout and no new transaction
    again = (await accountant.post(f"/api/bonuses/{bonus['id']}/pay")).json()
    assert again["payout"]["id"] == payout["id"]
    await mine(accountant, 3)
    confirmed = (await accountant.post(f"/api/bonuses/{bonus['id']}/pay")).json()
    assert confirmed["payout"]["status"] == "confirmed"
    assert len(transfers) == 1

    listed = (await accountant.get("/api/bonuses")).json()
    assert [(item["id"], item["status"]) for item in listed] == [(bonus["id"], "approved")]
    assert notifier.messages == ["Zeld: a bonus payout was sent."]

    raw = str((await session.execute(text("SELECT * FROM bonus"))).all())
    assert "150.00" not in raw and "Release of version 1" not in raw


async def test_only_a_draft_can_be_cancelled(
    accountant: AsyncClient, session: AsyncSession, company: Company, rates: FixedRates
) -> None:
    alice = await add_paid_employee(session, company, "alice")
    draft = await create(accountant, alice.employee.id)
    cancelled = await accountant.post(f"/api/bonuses/{draft['id']}/cancel")
    assert cancelled.json()["status"] == "cancelled"
    for action in ("cancel", "pay"):
        refused = await accountant.post(f"/api/bonuses/{draft['id']}/{action}")
        assert (refused.status_code, refused.json()["code"]) == (409, "bonus_state")

    paid = await create(accountant, alice.employee.id)
    await accountant.post(f"/api/bonuses/{paid['id']}/pay")
    refused = await accountant.post(f"/api/bonuses/{paid['id']}/cancel")
    assert refused.status_code == 409


async def test_bonus_needs_a_payable_employee(
    accountant: AsyncClient, session: AsyncSession, company: Company, rates: FixedRates
) -> None:
    alice = await add_paid_employee(session, company, "alice")
    paused = await accountant.post(f"/api/team/employees/{alice.employee.id}/pause")
    assert paused.status_code == 200, paused.text
    bonus = await create(accountant, alice.employee.id)
    refused = await accountant.post(f"/api/bonuses/{bonus['id']}/pay")
    assert (refused.status_code, refused.json()["code"]) == (409, "bonus_not_payable")
    assert (await accountant.get("/api/bonuses")).json()[0]["status"] == "draft"


async def test_bonus_validation_and_access(
    accountant: AsyncClient, session: AsyncSession, company: Company
) -> None:
    alice = await add_paid_employee(session, company, "alice")
    for amount in (150.5, "0", "-1", "1.001"):
        response = await accountant.post(
            "/api/bonuses",
            json={"employee_id": str(alice.employee.id), "amount": amount, "currency": "USD"},
        )
        assert response.status_code == 422, amount
    other = await accountant.post(
        "/api/bonuses",
        json={
            "employee_id": "00000000-0000-4000-8000-000000000000",
            "amount": "1.00",
            "currency": "USD",
        },
    )
    assert other.status_code == 404
    bonus = await create(accountant, alice.employee.id)

    await as_employee(accountant, alice)
    assert (await accountant.get("/api/bonuses")).status_code == 403
    assert (await accountant.post(f"/api/bonuses/{bonus['id']}/pay")).status_code == 403
