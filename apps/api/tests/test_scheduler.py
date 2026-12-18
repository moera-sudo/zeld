# SPDX-License-Identifier: AGPL-3.0-or-later
from collections.abc import AsyncIterator
from decimal import Decimal

import pytest
from httpx import AsyncClient
from pydantic import SecretStr
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from src.dependencies import get_wallet
from src.features.bonuses.constants import WAITS_FOR_SALARIES
from src.features.notifications.service import DisabledNotifier
from src.features.payouts.constants import PayoutKind
from src.features.payouts.models import Payout
from src.features.scheduler import service as scheduler_service
from src.features.team.models import Company
from src.main import app
from src.wallet.mock import MockWalletClient
from tests.payroll_helpers import (
    FixedRates,
    add_paid_employee,
    approve_period,
    as_employee,
    pay_period,
)


@pytest.fixture
async def poor_wallet(session: AsyncSession, company: Company) -> AsyncIterator[MockWalletClient]:
    """A company wallet with 0.25 ZEC: one salary of 100 USD at 500 USD/ZEC fits, two do not."""
    wallet = MockWalletClient(initial_balance_zat=25_000_000, seconds_per_block=86_400)
    created = await wallet.create_wallet(SecretStr("scheduler-wallet-password"))
    first_word = created.seed_phrase.get_secret_value().split()[0]
    await wallet.confirm_seed({1: SecretStr(first_word)})
    company.wallet_account_id = created.account_id
    await session.commit()
    app.dependency_overrides[get_wallet] = lambda: wallet
    yield wallet
    app.dependency_overrides.pop(get_wallet, None)


async def run_cycles(session: AsyncSession, wallet: MockWalletClient, company: Company) -> None:
    """A few scheduler cycles with blocks between them, the mock wallet waits for its change."""
    for _ in range(4):
        await scheduler_service.run_company_cycle(session, wallet, DisabledNotifier(), company.id)
        wallet.mine(10)


async def payout_states(session: AsyncSession) -> tuple[set[str], tuple[str, str | None]]:
    """Statuses of the salaries and the state of the only bonus."""
    payouts = list(await session.scalars(select(Payout).execution_options(populate_existing=True)))
    await session.commit()
    salaries = {payout.status.value for payout in payouts if payout.kind is PayoutKind.SALARY}
    [bonus] = [payout for payout in payouts if payout.kind is PayoutKind.BONUS]
    return salaries, (bonus.status.value, bonus.error_code)


async def test_scheduler_pays_the_period_first_and_then_the_waiting_bonus(
    accountant: AsyncClient,
    session: AsyncSession,
    company: Company,
    rates: FixedRates,
    poor_wallet: MockWalletClient,
) -> None:
    await add_paid_employee(session, company, "alice", salary=Decimal("100.00"))
    bob = await add_paid_employee(session, company, "bob", salary=Decimal("1.00"), priority=20)
    period_id = await approve_period(accountant, "2026-11-01", "2026-11-30")

    created = await accountant.post(
        "/api/bonuses",
        json={"employee_id": str(bob.employee.id), "amount": "100.00", "currency": "USD"},
    )
    paid = await accountant.post(f"/api/bonuses/{created.json()['id']}/pay")
    assert paid.status_code == 200, paid.text
    # **Important: the bonus must not take the money the approved salaries wait for
    assert (paid.json()["payout"]["status"], paid.json()["payout"]["error_code"]) == (
        "pending",
        WAITS_FOR_SALARIES,
    )

    # Nobody presses "process": the scheduler sends the period, the bonus waits for money
    await run_cycles(session, poor_wallet, company)
    salaries, bonus = await payout_states(session)
    assert salaries == {"confirmed"}
    assert bonus == ("pending", "insufficient_funds")
    period = await accountant.get(f"/api/payroll/periods/{period_id}/preview")
    assert period.json()["period"]["status"] == "completed"

    poor_wallet.deposit(50_000_000)
    poor_wallet.mine(10)
    await run_cycles(session, poor_wallet, company)
    _, bonus = await payout_states(session)
    assert bonus == ("confirmed", None)


async def test_employee_sees_only_own_payouts(
    accountant: AsyncClient, session: AsyncSession, company: Company, rates: FixedRates
) -> None:
    alice = await add_paid_employee(session, company, "alice")
    bob = await add_paid_employee(session, company, "bob")
    await pay_period(accountant)

    refused = await accountant.get("/api/employee/payouts")
    assert refused.status_code == 403

    await as_employee(accountant, alice)
    mine = await accountant.get("/api/employee/payouts")
    assert mine.status_code == 200, mine.text
    [payout] = mine.json()
    assert (payout["kind"], payout["status"]) == ("salary", "confirmed")
    assert "address" not in payout and "memo" not in payout and "employee_id" not in payout

    await as_employee(accountant, bob)
    [other] = (await accountant.get("/api/employee/payouts")).json()
    assert other["id"] != payout["id"]
