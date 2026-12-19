# SPDX-License-Identifier: AGPL-3.0-or-later
import asyncio
import uuid
from collections.abc import AsyncIterator
from dataclasses import dataclass, replace
from datetime import UTC, datetime, timedelta
from decimal import Decimal

import pytest
from httpx import AsyncClient
from pydantic import SecretStr
from sqlalchemy import select, text, update
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from src.features.journal.models import JournalEntry
from src.features.payouts import service as payouts_service
from src.features.payouts.constants import PayoutKind, PayoutStatus
from src.features.payouts.exceptions import (
    EmployeeNotPayableError,
    PayoutAddressChangedError,
    PayoutFrozenError,
    PayoutInFlightError,
    PayoutNotCancellableError,
    PayoutNotFoundError,
)
from src.features.payouts.models import Payout
from src.features.payouts.schemas import PayoutData
from src.features.team.constants import AddressStatus, Currency, EmployeeStatus
from src.features.team.models import Company, Employee, EmployeeAddress
from src.wallet.mock import MockFault, MockWalletClient
from tests import factories
from tests.helpers import register_employee

TAZ = 100_000_000
PASSWORD = SecretStr("wallet-password")


@dataclass
class Payroll:
    """A company with money and one employee who can be paid."""

    sessions: async_sessionmaker[AsyncSession]
    wallet: MockWalletClient
    company: Company
    employee: Employee
    data: PayoutData

    async def prepare(self, data: PayoutData | None = None) -> Payout:
        async with self.sessions() as db:
            payout = await payouts_service.prepare(db, self.company.id, data or self.data)
            await db.commit()
            return payout

    async def execute(self, payout: Payout) -> Payout:
        async with self.sessions() as db:
            return await payouts_service.execute(db, self.wallet, self.company.id, payout.id)

    async def reconcile(self) -> None:
        async with self.sessions() as db:
            await payouts_service.reconcile(db, self.wallet, self.company.id)

    async def reload(self, payout: Payout) -> Payout:
        async with self.sessions() as db:
            return await payouts_service.get_payout(db, self.company.id, payout.id)

    async def cancel(self, payout: Payout) -> Payout:
        async with self.sessions() as db:
            return await payouts_service.cancel(
                db, self.wallet, self.company.id, payout.id, user_id=None
            )

    async def reserved(self) -> int:
        async with self.sessions() as db:
            return await payouts_service.get_reserved_amount(db, self.company.id)

    @property
    def transactions(self) -> int:
        return len(self.wallet.chain.state.transactions)


@pytest.fixture
async def payroll(session_factory: async_sessionmaker[AsyncSession]) -> AsyncIterator[Payroll]:
    wallet = MockWalletClient(initial_balance_zat=10 * TAZ)
    created = await wallet.create_wallet(PASSWORD)
    first_word = created.seed_phrase.get_secret_value().split()[0]
    await wallet.confirm_seed({1: SecretStr(first_word)})
    async with session_factory() as db:
        company = await factories.create_company(db)
        company.wallet_account_id = created.account_id
        employee = await factories.create_employee(db, company)
        employee.status = EmployeeStatus.ACTIVE
        await factories.create_verified_address(db, employee.id)
    data = PayoutData(
        employee_id=employee.id,
        kind=PayoutKind.SALARY,
        source_id=uuid.uuid4(),
        amount_zat=TAZ,
        fiat_amount=Decimal("1234.56"),
        currency=Currency.USD,
        rate=Decimal("617"),
        memo="zeld:payslip:v1:secret-memo",
    )
    yield Payroll(session_factory, wallet, company, employee, data)


async def test_successful_payout(payroll: Payroll) -> None:
    payout = await payroll.prepare()
    assert payout.idempotency_key == f"salary:{payroll.employee.id}:{payroll.data.source_id}"
    assert payout.status is PayoutStatus.PENDING

    sent = await payroll.execute(payout)
    assert (sent.status, sent.attempt, sent.error_code) == (PayoutStatus.SENT, 1, None)
    assert sent.txid and sent.sent_at
    send = payroll.wallet.chain.state.sends[payout.idempotency_key]
    assert (send.amount_zat, send.memo) == (TAZ, payroll.data.memo)

    payroll.wallet.mine(2)
    await payroll.reconcile()
    assert (await payroll.reload(payout)).status is PayoutStatus.SENT
    payroll.wallet.mine(1)
    await payroll.reconcile()
    confirmed = await payroll.reload(payout)
    assert confirmed.status is PayoutStatus.CONFIRMED and confirmed.confirmed_at

    async with payroll.sessions() as db:
        query = select(JournalEntry.action).order_by(JournalEntry.created_at)
        assert list(await db.scalars(query)) == [
            "payout.prepared",
            "payout.sent",
            "payout.confirmed",
        ]


async def test_prepare_twice_gives_one_payout(payroll: Payroll) -> None:
    payouts = await asyncio.gather(*(payroll.prepare() for _ in range(3)))
    assert len({payout.id for payout in payouts}) == 1


async def test_bonus_has_its_own_key(payroll: Payroll) -> None:
    salary = await payroll.prepare()
    bonus = await payroll.prepare(replace(payroll.data, kind=PayoutKind.BONUS))
    assert bonus.id != salary.id
    assert bonus.idempotency_key == f"bonus:{payroll.data.source_id}"


async def test_simultaneous_workers_pay_once(payroll: Payroll) -> None:
    payout = await payroll.prepare()
    await asyncio.gather(*(payroll.execute(payout) for _ in range(5)))
    assert payroll.transactions == 1
    assert (await payroll.reload(payout)).status is PayoutStatus.SENT
    await payroll.execute(payout)
    assert payroll.transactions == 1


async def test_data_changes_only_before_sending(payroll: Payroll) -> None:
    payout = await payroll.prepare()
    changed = replace(payroll.data, amount_zat=2 * TAZ)
    assert (await payroll.prepare(changed)).amount_zat == 2 * TAZ
    # A clear refusal does not freeze the payout either, the next rate may be used
    await payroll.wallet.lock()
    assert (await payroll.execute(payout)).error_code == "wallet_locked"
    await payroll.wallet.unlock(PASSWORD)
    await payroll.prepare()

    await payroll.execute(payout)
    assert (await payroll.prepare()).id == payout.id
    with pytest.raises(PayoutFrozenError):
        await payroll.prepare(changed)
    assert (await payroll.reload(payout)).amount_zat == TAZ


async def test_lost_answer_after_sending(payroll: Payroll) -> None:
    payout = await payroll.prepare()
    payroll.wallet.fail_next(MockFault.TIMEOUT_AFTER_SEND)
    unknown = await payroll.execute(payout)
    assert (unknown.status, unknown.error_code) == (PayoutStatus.UNKNOWN, "wallet_timeout")
    assert await payroll.reserved() == TAZ

    # Nothing is sent while the outcome is unknown
    assert (await payroll.execute(payout)).status is PayoutStatus.UNKNOWN
    with pytest.raises(PayoutFrozenError):
        await payroll.prepare(replace(payroll.data, amount_zat=1))
    await payroll.reconcile()
    assert (await payroll.reload(payout)).status is PayoutStatus.SENT
    assert payroll.transactions == 1
    assert await payroll.reserved() == 0


async def test_lost_request(payroll: Payroll) -> None:
    payout = await payroll.prepare()
    payroll.wallet.fail_next(MockFault.TIMEOUT_BEFORE_SEND)
    assert (await payroll.execute(payout)).status is PayoutStatus.UNKNOWN
    await payroll.reconcile()
    assert (await payroll.reload(payout)).status is PayoutStatus.PENDING
    # The lost request may still arrive, so the data must stay the same
    with pytest.raises(PayoutFrozenError):
        await payroll.prepare(replace(payroll.data, amount_zat=1))
    assert (await payroll.execute(payout)).status is PayoutStatus.SENT
    assert payroll.transactions == 1


async def test_server_stopped_during_sending(
    payroll: Payroll, monkeypatch: pytest.MonkeyPatch
) -> None:
    payout = await payroll.prepare()
    original_send = payroll.wallet.send

    async def send_and_crash(*args: object) -> None:
        await original_send(*args)  # type: ignore[arg-type]
        raise asyncio.CancelledError

    monkeypatch.setattr(payroll.wallet, "send", send_and_crash)
    with pytest.raises(asyncio.CancelledError):
        await payroll.execute(payout)
    assert (await payroll.reload(payout)).status is PayoutStatus.SENDING
    assert await payroll.reserved() == TAZ

    # A fresh `sending` belongs to a working request and is not touched
    await payroll.reconcile()
    assert (await payroll.reload(payout)).status is PayoutStatus.SENDING
    async with payroll.sessions() as db:
        await db.execute(update(Payout).values(started_at=datetime.now(UTC) - timedelta(hours=1)))
        await db.commit()
    await payroll.reconcile()
    assert (await payroll.reload(payout)).status is PayoutStatus.SENT
    assert payroll.transactions == 1


async def test_expired_transaction_is_replaced(payroll: Payroll) -> None:
    payout = await payroll.prepare()
    payroll.wallet.chain.mining_paused = True
    first = await payroll.execute(payout)
    payroll.wallet.mine(125)
    await payroll.reconcile()
    # The expiry height has passed, but the safety margin has not
    assert (await payroll.reload(payout)).status is PayoutStatus.SENT
    assert (await payroll.execute(payout)).txid == first.txid

    payroll.wallet.mine(10)
    await payroll.reconcile()
    expired = await payroll.reload(payout)
    assert (expired.status, expired.error_code) == (PayoutStatus.PENDING, "transaction_expired")
    with pytest.raises(PayoutFrozenError):
        await payroll.prepare(replace(payroll.data, amount_zat=1))

    payroll.wallet.chain.mining_paused = False
    second = await payroll.execute(payout)
    assert (second.status, second.attempt) == (PayoutStatus.SENT, 2)
    assert second.txid != first.txid


async def test_wallet_without_records_is_not_trusted(payroll: Payroll) -> None:
    payout = await payroll.prepare()
    await payroll.execute(payout)
    payroll.wallet.chain.state.sends.clear()
    await payroll.reconcile()
    lost = await payroll.reload(payout)
    assert (lost.status, lost.error_code) == (PayoutStatus.UNKNOWN, "wallet_record_missing")
    await payroll.reconcile()
    await payroll.execute(payout)
    assert payroll.transactions == 1


async def test_not_enough_money(payroll: Payroll) -> None:
    payout = await payroll.prepare(replace(payroll.data, amount_zat=50 * TAZ))
    refused = await payroll.execute(payout)
    assert (refused.status, refused.error_code) == (PayoutStatus.PENDING, "insufficient_funds")
    payroll.wallet.deposit(50 * TAZ)
    assert (await payroll.execute(payout)).error_code == "funds_pending"
    payroll.wallet.mine(10)
    assert (await payroll.execute(payout)).status is PayoutStatus.SENT
    assert payroll.transactions == 1


async def test_wallet_is_down(payroll: Payroll) -> None:
    payout = await payroll.prepare()
    payroll.wallet.fail_next(MockFault.UNAVAILABLE)
    refused = await payroll.execute(payout)
    assert (refused.status, refused.error_code) == (PayoutStatus.PENDING, "wallet_unavailable")
    await payroll.execute(payout)
    payroll.wallet.mine(3)
    payroll.wallet.fail_next(MockFault.UNAVAILABLE)
    await payroll.reconcile()
    assert (await payroll.reload(payout)).status is PayoutStatus.SENT


async def test_only_active_employee_is_paid(payroll: Payroll) -> None:
    payout = await payroll.prepare()
    for status in set(EmployeeStatus) - {EmployeeStatus.ACTIVE}:
        async with payroll.sessions() as db:
            await db.execute(update(Employee).values(status=status))
            await db.commit()
        with pytest.raises(EmployeeNotPayableError):
            await payroll.execute(payout)
    async with payroll.sessions() as db:
        await db.execute(update(Employee).values(status=EmployeeStatus.ACTIVE))
        await db.execute(update(EmployeeAddress).values(status=AddressStatus.REPLACED))
        await db.commit()
    with pytest.raises(EmployeeNotPayableError):
        await payroll.execute(payout)
    assert payroll.transactions == 0


async def test_address_change(payroll: Payroll) -> None:
    async def change_address() -> str:
        async with payroll.sessions() as db:
            await db.execute(update(EmployeeAddress).values(status=AddressStatus.REPLACED))
            return (await factories.create_verified_address(db, payroll.employee.id)).address

    payout = await payroll.prepare()
    new_address = await change_address()
    payroll.wallet.fail_next(MockFault.TIMEOUT_BEFORE_SEND)
    assert (await payroll.execute(payout)).address == new_address
    await payroll.reconcile()
    # The lost request with the old address may still arrive
    await change_address()
    with pytest.raises(PayoutAddressChangedError):
        await payroll.execute(payout)
    assert payroll.transactions == 0


async def test_other_company(payroll: Payroll) -> None:
    payout = await payroll.prepare()
    async with payroll.sessions() as db:
        other = await factories.create_company(db, "Other")
        with pytest.raises(PayoutNotFoundError):
            await payouts_service.execute(db, payroll.wallet, other.id, payout.id)


async def test_amounts_are_encrypted(payroll: Payroll, caplog: pytest.LogCaptureFixture) -> None:
    payout = await payroll.execute(await payroll.prepare())
    async with payroll.sessions() as db:
        rows = str((await db.execute(text("SELECT * FROM payout"))).all())
        journal = str((await db.execute(text("SELECT * FROM journal_entry"))).all())
    for secret in (str(TAZ), "1234.56", "secret-memo", payout.address or ""):
        assert secret not in rows
        assert secret not in journal
        assert secret not in caplog.text
    assert str(TAZ) not in repr(payroll.data)


async def test_api(accountant: AsyncClient, session: AsyncSession) -> None:
    company = (await session.scalars(select(Company))).one()
    employee = await factories.create_employee(session, company)
    employee.status = EmployeeStatus.ACTIVE
    await factories.create_verified_address(session, employee.id)
    data = PayoutData(
        employee_id=employee.id,
        kind=PayoutKind.SALARY,
        source_id=uuid.uuid4(),
        amount_zat=TAZ,
        fiat_amount=Decimal("1234.56"),
        currency=Currency.USD,
        rate=Decimal("617"),
        memo="memo",
    )
    payout = await payouts_service.prepare(session, company.id, data)
    await session.commit()
    url = f"/api/payouts/{payout.id}"

    body = (await accountant.get(url)).json()
    assert (body["status"], body["fiat_amount"]) == ("pending", "1234.56")
    assert "memo" not in body and "address" not in body
    assert (await accountant.get("/api/payouts", params={"status": "pending"})).json() == [body]
    assert (await accountant.get("/api/payouts", params={"status": "sent"})).json() == []
    other_employee = {"employee_id": str(uuid.uuid4())}
    assert (await accountant.get("/api/payouts", params=other_employee)).json() == []

    await accountant.post("/api/dev/wallet/faults", json={"fault": "timeout_after_send"})
    assert (await accountant.post(f"{url}/retry")).json()["status"] == "unknown"
    again = await accountant.post(f"{url}/retry")
    assert (again.status_code, again.json()["code"]) == (409, "payout_already_sent")
    assert len((await accountant.get("/api/dev/wallet/sent")).json()) == 1

    other_company = await factories.create_company(session, "Other")
    stranger = await factories.create_employee(session, other_company)
    foreign = await payouts_service.prepare(
        session, other_company.id, replace(data, employee_id=stranger.id)
    )
    await session.commit()
    requests = [("GET", f"/api/payouts/{foreign.id}"), ("POST", f"/api/payouts/{foreign.id}/retry")]
    for method, path in requests:
        assert (await accountant.request(method, path)).json()["code"] == "payout_not_found"

    colleague = await factories.create_employee(session, company)
    await register_employee(accountant, str(colleague.id))
    for method, path in [("GET", "/api/payouts"), *requests]:
        assert (await accountant.request(method, path)).json()["code"] == "accountant_only"
    accountant.headers.pop("Authorization")
    for method, path in [("GET", "/api/payouts"), *requests]:
        assert (await accountant.request(method, path)).status_code == 401


async def test_cancelled_payout_is_never_sent(payroll: Payroll) -> None:
    payout = await payroll.prepare(replace(payroll.data, amount_zat=50 * TAZ))
    assert (await payroll.execute(payout)).error_code == "insufficient_funds"
    cancelled = await payroll.cancel(payout)
    assert (cancelled.status, cancelled.error_code) == (PayoutStatus.CANCELLED, "payout_cancelled")

    payroll.wallet.deposit(50 * TAZ)
    payroll.wallet.mine(10)
    assert (await payroll.execute(payout)).status is PayoutStatus.CANCELLED
    assert payroll.transactions == 0
    async with payroll.sessions() as db:
        actions = await db.scalars(select(JournalEntry.action))
        assert "payout.cancelled" in set(actions)


async def test_payout_that_may_have_left_cannot_be_cancelled(payroll: Payroll) -> None:
    unknown = await payroll.prepare()
    payroll.wallet.fail_next(MockFault.TIMEOUT_AFTER_SEND)
    assert (await payroll.execute(unknown)).status is PayoutStatus.UNKNOWN
    with pytest.raises(PayoutNotCancellableError):
        await payroll.cancel(unknown)

    await payroll.reconcile()
    assert (await payroll.reload(unknown)).status is PayoutStatus.SENT
    with pytest.raises(PayoutNotCancellableError):
        await payroll.cancel(unknown)
    assert payroll.transactions == 1


async def test_frozen_payout_is_cancelled_only_without_a_live_transaction(
    payroll: Payroll,
) -> None:
    payout = await payroll.prepare()
    await payroll.execute(payout)
    # The database says pending, but the wallet has the transaction: the wallet wins
    async with payroll.sessions() as db:
        await db.execute(update(Payout).values(status=PayoutStatus.PENDING))
        await db.commit()
    with pytest.raises(PayoutInFlightError):
        await payroll.cancel(payout)
    assert (await payroll.reload(payout)).status is PayoutStatus.PENDING


async def test_lost_request_can_be_cancelled(payroll: Payroll) -> None:
    payout = await payroll.prepare()
    payroll.wallet.fail_next(MockFault.TIMEOUT_BEFORE_SEND)
    await payroll.execute(payout)
    await payroll.reconcile()
    assert (await payroll.reload(payout)).is_frozen
    assert (await payroll.cancel(payout)).status is PayoutStatus.CANCELLED
    assert (await payroll.execute(payout)).status is PayoutStatus.CANCELLED
    assert payroll.transactions == 0


async def test_expired_transaction_can_be_cancelled(payroll: Payroll) -> None:
    payout = await payroll.prepare()
    payroll.wallet.chain.mining_paused = True
    await payroll.execute(payout)
    payroll.wallet.mine(135)
    await payroll.reconcile()
    assert (await payroll.reload(payout)).error_code == "transaction_expired"
    assert (await payroll.cancel(payout)).status is PayoutStatus.CANCELLED
    payroll.wallet.chain.mining_paused = False
    assert (await payroll.execute(payout)).status is PayoutStatus.CANCELLED
