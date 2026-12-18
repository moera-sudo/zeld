# SPDX-License-Identifier: AGPL-3.0-or-later
# Paid employees and payroll periods for tests of documents, ZNS, bonuses and reports.
import uuid
from collections.abc import AsyncIterator, Iterator
from dataclasses import dataclass
from datetime import UTC, date, datetime
from decimal import Decimal

import pytest
from httpx import AsyncClient
from pydantic import SecretStr
from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from src.dependencies import get_wallet
from src.features.notifications.service import DisabledNotifier, get_notifier
from src.features.payroll.models import SalarySetting
from src.features.payroll.rates import RateQuote, get_exchange_rate_provider
from src.features.scheduler import service as scheduler_service
from src.features.team.constants import Currency, EmployeeStatus
from src.features.team.models import Company, Employee
from src.features.zns.resolver import MockZnsResolver, get_zns_resolver
from src.main import app
from src.wallet.mock import MockWalletClient
from src.wallet.schemas import SendRequest, SendResult
from tests import factories
from tests.helpers import sign_in

# 1 ZEC = 500 USD, so 100 USD is 0.2 ZEC
USD_PER_ZEC = Decimal("500.000000000000")


class FixedRates:
    def __init__(self, usd: Decimal = USD_PER_ZEC) -> None:
        self.usd = usd

    async def get_rates(self, currencies: set[Currency]) -> dict[Currency, RateQuote]:
        return {
            currency: RateQuote(self.usd, datetime.now(UTC), "test-provider")
            for currency in currencies
        }


class RecordingNotifier:
    configured = True

    def __init__(self) -> None:
        self.messages: list[str] = []

    async def send(self, text: str) -> bool:
        self.messages.append(text)
        return True


@dataclass
class PaidEmployee:
    employee: Employee
    login: str
    password: str
    address: str


@pytest.fixture
def rates() -> Iterator[FixedRates]:
    provider = FixedRates()
    app.dependency_overrides[get_exchange_rate_provider] = lambda: provider
    yield provider
    app.dependency_overrides.pop(get_exchange_rate_provider, None)


@pytest.fixture
def notifier() -> Iterator[RecordingNotifier]:
    recording = RecordingNotifier()
    app.dependency_overrides[get_notifier] = lambda: recording
    yield recording
    app.dependency_overrides.pop(get_notifier, None)


@pytest.fixture
def zns() -> Iterator[MockZnsResolver]:
    resolver = MockZnsResolver()
    app.dependency_overrides[get_zns_resolver] = lambda: resolver
    yield resolver
    app.dependency_overrides.pop(get_zns_resolver, None)


@pytest.fixture
def transfers(monkeypatch: pytest.MonkeyPatch) -> list[SendRequest]:
    """Everything that was passed to the wallet for sending."""
    requests: list[SendRequest] = []
    original_send = MockWalletClient.send

    async def send(wallet: MockWalletClient, account_id: str, request: SendRequest) -> SendResult:
        requests.append(request)
        return await original_send(wallet, account_id, request)

    monkeypatch.setattr(MockWalletClient, "send", send)
    return requests


@pytest.fixture
async def company(accountant: AsyncClient, session: AsyncSession) -> AsyncIterator[Company]:
    yield (await session.scalars(select(Company))).one()


async def add_paid_employee(
    session: AsyncSession,
    company: Company,
    login: str,
    *,
    salary: Decimal = Decimal("100.00"),
    priority: int = 10,
) -> PaidEmployee:
    """An active employee with a login, a verified address and a salary."""
    password = f"{login}-password-1"
    employee = await factories.create_employee(session, company, f"Person {login}")
    user = await factories.create_employee_user(session, login, password)
    address = await factories.create_verified_address(session, employee.id)
    await session.execute(
        update(Employee)
        .where(Employee.id == employee.id)
        .values(user_id=user.id, status=EmployeeStatus.ACTIVE)
    )
    session.add(
        SalarySetting(
            employee_id=employee.id,
            amount=salary,
            currency=Currency.USD,
            priority=priority,
            payout_date=date(2027, 1, 1),
            payout_time=datetime.min.time(),
            timezone="UTC",
        )
    )
    await session.commit()
    return PaidEmployee(employee, login, password, address.address)


async def approve_period(client: AsyncClient, start: str, end: str) -> str:
    created = await client.post(
        "/api/payroll/periods", json={"period_start": start, "period_end": end}
    )
    assert created.status_code == 201, created.text
    period_id = created.json()["id"]
    approved = await client.post(f"/api/payroll/periods/{period_id}/approve")
    assert approved.status_code == 200, approved.text
    return period_id


async def process(client: AsyncClient, period_id: str) -> dict:
    response = await client.post(f"/api/payroll/periods/{period_id}/process")
    assert response.status_code == 200, response.text
    return response.json()


async def mine(client: AsyncClient, blocks: int = 3) -> None:
    response = await client.post("/api/dev/wallet/mine", json={"blocks": blocks})
    assert response.status_code == 200, response.text


async def pay_period(
    client: AsyncClient, start: str = "2026-11-01", end: str = "2026-11-30"
) -> str:
    """Approve, send and confirm every payout of a new period."""
    period_id = await approve_period(client, start, end)
    await complete_period(client, period_id)
    return period_id


async def complete_period(client: AsyncClient, period_id: str, rounds: int = 6) -> dict:
    """The mock wallet waits for its change, so later payouts need more blocks."""
    body = await process(client, period_id)
    for _ in range(rounds):
        if body["period"]["status"] == "completed":
            return body
        await mine(client, 10)
        body = await process(client, period_id)
    raise AssertionError(f"period is not completed: {body}")


def payout_of(body: dict, employee_id: uuid.UUID) -> dict:
    return next(item for item in body["payouts"] if item["employee_id"] == str(employee_id))


async def as_employee(client: AsyncClient, person: PaidEmployee) -> None:
    response = await sign_in(client, person.login, person.password)
    assert response.status_code == 200, response.text


async def as_accountant(client: AsyncClient) -> None:
    response = await sign_in(client)
    assert response.status_code == 200, response.text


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
