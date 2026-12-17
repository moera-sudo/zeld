# SPDX-License-Identifier: AGPL-3.0-or-later
import asyncio
import logging
import uuid
from datetime import UTC, datetime, timedelta

import pytest
from httpx import AsyncClient, Response
from sqlalchemy import select, text, update
from sqlalchemy.ext.asyncio import AsyncSession

from src.features.auth.models import RefreshSession
from src.features.journal.models import JournalEntry
from src.features.team import service as team_service
from src.features.team.models import EmployeeAddress
from src.wallet.mock import MockWalletClient
from src.wallet.mock_chain import BECH32_CHARS, random_address
from src.wallet.schemas import SendRequest, SendResult
from tests.helpers import LOGIN, PASSWORD, add_employee, register_employee, sign_in

URL = "/api/employee/address"


@pytest.fixture
async def employee_id(accountant: AsyncClient) -> uuid.UUID:
    """The `accountant` client becomes the registered employee."""
    employee_id = await add_employee(accountant)
    await register_employee(accountant, employee_id)
    return uuid.UUID(employee_id)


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


async def add_address(client: AsyncClient, address: str) -> Response:
    return await client.post(URL, json={"address": address})


async def confirm(client: AsyncClient, code: str) -> Response:
    return await client.post(f"{URL}/confirm", json={"code": code})


async def get_status(client: AsyncClient) -> str:
    return (await client.get("/api/employee/me")).json()["status"]


async def skip_time(session: AsyncSession, time: timedelta = timedelta(minutes=2)) -> None:
    """Move all checks to the past, so the next transfer is allowed."""
    await session.execute(
        update(EmployeeAddress).values(created_at=EmployeeAddress.created_at - time)
    )
    await session.commit()


async def verify_address(client: AsyncClient, transfers: list[SendRequest], address: str) -> None:
    assert (await add_address(client, address)).status_code == 201
    assert (await confirm(client, transfers[-1].memo)).status_code == 200


def wrong_code(transfers: list[SendRequest]) -> str:
    return f"{(int(transfers[-1].memo) + 1) % 1_000_000:06}"


async def test_address_is_verified_by_code(
    accountant: AsyncClient, employee_id: uuid.UUID, transfers: list[SendRequest]
) -> None:
    missing = await accountant.get(URL)
    assert (missing.status_code, missing.json()["code"]) == (404, "address_not_found")

    address = random_address()
    added = await add_address(accountant, f" {address} ")
    assert added.status_code == 201, added.text
    assert (added.json()["address"], added.json()["status"]) == (address, "pending")
    assert await get_status(accountant) == "pending_verification"

    transfer = transfers[0]
    assert (transfer.to, transfer.amount_zat) == (address, 1_000)
    assert transfer.idempotency_key.startswith("verify:")
    assert len(transfer.memo) == 6 and transfer.memo.isdigit()

    # The mock shows the same transfer instead of a real wallet of the employee
    sent = (await accountant.get("/api/dev/wallet/sent")).json()
    assert [(item["to"], item["memo"]) for item in sent] == [(address, transfer.memo)]

    confirmed = await confirm(accountant, transfer.memo)
    assert (confirmed.status_code, confirmed.json()["status"]) == (200, "verified")
    assert (await accountant.get(URL)).json() == confirmed.json()
    assert await get_status(accountant) == "active"
    # The code works once
    assert (await confirm(accountant, transfer.memo)).json()["code"] == "no_pending_code"
    again = await add_address(accountant, address)
    assert (again.status_code, again.json()["code"]) == (409, "address_already_verified")


@pytest.mark.parametrize(
    ("address", "code"),
    [
        ("hello", "invalid_address"),
        ("tm" + "a" * 33, "address_not_shielded"),
        ("ztestsapling1" + "q" * 75, "address_not_shielded"),
        ("u1" + BECH32_CHARS * 4, "wrong_network"),
        ("t1" + "a" * 33, "wrong_network"),
    ],
)
async def test_unsuitable_address(
    accountant: AsyncClient,
    employee_id: uuid.UUID,
    transfers: list[SendRequest],
    address: str,
    code: str,
) -> None:
    response = await add_address(accountant, address)
    assert (response.status_code, response.json()["code"]) == (422, code)
    assert transfers == []


async def test_wrong_codes_are_limited(
    accountant: AsyncClient, employee_id: uuid.UUID, transfers: list[SendRequest]
) -> None:
    await add_address(accountant, random_address())
    # Parallel guesses are counted one by one
    responses = await asyncio.gather(
        *(confirm(accountant, wrong_code(transfers)) for _ in range(7))
    )
    codes = sorted(response.json()["code"] for response in responses)
    assert codes == ["no_pending_code"] * 2 + ["wrong_code"] * 5
    last = (await accountant.get(URL)).json()
    assert (last["status"], last["attempts_left"]) == ("failed", 0)
    assert (await confirm(accountant, transfers[0].memo)).status_code == 409
    assert await get_status(accountant) == "pending_verification"


async def test_expired_code(
    accountant: AsyncClient,
    employee_id: uuid.UUID,
    transfers: list[SendRequest],
    session: AsyncSession,
) -> None:
    await add_address(accountant, random_address())
    past = datetime.now(UTC) - timedelta(seconds=1)
    await session.execute(update(EmployeeAddress).values(code_expires_at=past))
    await session.commit()
    expired = await confirm(accountant, transfers[0].memo)
    assert (expired.status_code, expired.json()["code"]) == (409, "no_pending_code")


async def test_transfers_are_limited(
    accountant: AsyncClient,
    employee_id: uuid.UUID,
    transfers: list[SendRequest],
    session: AsyncSession,
) -> None:
    address = random_address()
    responses = await asyncio.gather(*(add_address(accountant, address) for _ in range(3)))
    assert sorted(response.status_code for response in responses) == [201, 429, 429]
    assert len(transfers) == 1

    for _ in range(4):
        await skip_time(session)
        await accountant.post("/api/dev/wallet/mine", json={"blocks": 10})
        assert (await add_address(accountant, address)).status_code == 201
    await skip_time(session)
    limited = await add_address(accountant, address)
    assert (limited.status_code, limited.json()["code"]) == (429, "too_many_transfers")
    assert int(limited.headers["Retry-After"]) > 23 * 60 * 60
    await skip_time(session, timedelta(days=1))
    await accountant.post("/api/dev/wallet/mine", json={"blocks": 10})
    assert (await add_address(accountant, address)).status_code == 201


async def test_new_transfer_replaces_the_code(
    accountant: AsyncClient,
    employee_id: uuid.UUID,
    transfers: list[SendRequest],
    session: AsyncSession,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    codes = iter([111111, 222222])
    monkeypatch.setattr("secrets.randbelow", lambda _: next(codes))
    address = random_address()
    await add_address(accountant, address)
    await skip_time(session)
    await accountant.post("/api/dev/wallet/mine", json={"blocks": 10})
    assert (await add_address(accountant, address)).status_code == 201
    assert (await confirm(accountant, "111111")).json()["code"] == "wrong_code"
    assert (await confirm(accountant, "222222")).is_success


async def test_address_change_stops_payouts(
    accountant: AsyncClient,
    employee_id: uuid.UUID,
    transfers: list[SendRequest],
    session: AsyncSession,
) -> None:
    await verify_address(accountant, transfers, random_address())
    await skip_time(session)
    await accountant.post("/api/dev/wallet/mine", json={"blocks": 10})

    new_address = random_address()
    assert (await add_address(accountant, new_address)).status_code == 201
    assert await get_status(accountant) == "pending_verification"
    assert await team_service.get_verified_address(session, employee_id) is None

    assert (await confirm(accountant, transfers[-1].memo)).is_success
    assert await get_status(accountant) == "active"
    verified = await team_service.get_verified_address(session, employee_id)
    assert verified and verified.address == new_address


async def test_address_change_does_not_end_a_pause(
    accountant: AsyncClient,
    employee_id: uuid.UUID,
    transfers: list[SendRequest],
    session: AsyncSession,
) -> None:
    async def change_status(action: str) -> str:
        employee_token = accountant.headers["Authorization"]
        await sign_in(accountant, LOGIN, PASSWORD)
        response = await accountant.post(f"/api/team/employees/{employee_id}/{action}")
        accountant.headers["Authorization"] = employee_token
        return response.json()["status"]

    async def request_new_address() -> None:
        await skip_time(session)
        await accountant.post("/api/dev/wallet/mine", json={"blocks": 10})
        assert (await add_address(accountant, random_address())).status_code == 201

    await verify_address(accountant, transfers, random_address())
    assert await change_status("pause") == "paused"
    await request_new_address()
    assert await get_status(accountant) == "paused"
    assert (await confirm(accountant, transfers[-1].memo)).is_success
    assert await get_status(accountant) == "paused"

    # Resuming in the middle of a check must not skip it
    await request_new_address()
    assert await change_status("resume") == "pending_verification"
    assert (await confirm(accountant, transfers[-1].memo)).is_success
    assert await get_status(accountant) == "active"


async def test_refused_transfer_keeps_the_old_address(
    accountant: AsyncClient,
    employee_id: uuid.UUID,
    transfers: list[SendRequest],
    session: AsyncSession,
) -> None:
    address = random_address()
    await verify_address(accountant, transfers, address)
    await skip_time(session)
    # The change of the first transfer is not confirmed yet, so there is nothing to spend
    delayed = await add_address(accountant, random_address())
    assert (delayed.status_code, delayed.json()["code"]) == (503, "test_transfer_delayed")

    employee_token = accountant.headers["Authorization"]
    await sign_in(accountant, LOGIN, PASSWORD)
    await accountant.post("/api/account/lock")
    accountant.headers["Authorization"] = employee_token
    refused = await add_address(accountant, random_address())
    assert (refused.status_code, refused.json()["code"]) == (503, "test_transfer_failed")
    assert await get_status(accountant) == "active"
    last = (await accountant.get(URL)).json()
    assert (last["address"], last["status"]) == (address, "verified")


@pytest.mark.parametrize("fault", ["timeout_before_send", "timeout_after_send"])
async def test_lost_wallet_answer(
    accountant: AsyncClient, employee_id: uuid.UUID, transfers: list[SendRequest], fault: str
) -> None:
    await accountant.post("/api/dev/wallet/faults", json={"fault": fault})
    # The code may have been sent, so it is accepted
    assert (await add_address(accountant, random_address())).status_code == 201
    assert len(transfers) == 1
    assert (await confirm(accountant, transfers[0].memo)).is_success


async def test_access(
    accountant: AsyncClient,
    employee_id: uuid.UUID,
    transfers: list[SendRequest],
    session: AsyncSession,
) -> None:
    employee_token = accountant.headers["Authorization"]
    requests = [
        ("GET", URL, None),
        ("POST", URL, {"address": random_address()}),
        ("POST", f"{URL}/confirm", {"code": "123456"}),
    ]
    await add_address(accountant, random_address())

    # A colleague does not see the address and cannot confirm it
    await sign_in(accountant, LOGIN, PASSWORD)
    await register_employee(accountant, await add_employee(accountant, "Colleague"), "colleague")
    assert (await accountant.get(URL)).status_code == 404
    assert (await confirm(accountant, transfers[0].memo)).json()["code"] == "no_pending_code"

    await sign_in(accountant, LOGIN, PASSWORD)
    for method, path, body in requests:
        response = await accountant.request(method, path, json=body)
        assert (response.status_code, response.json()["code"]) == (403, "employee_only")
    accountant.headers.pop("Authorization")
    for method, path, body in requests:
        assert (await accountant.request(method, path, json=body)).status_code == 401

    accountant.headers["Authorization"] = employee_token
    long_ago = datetime.now(UTC) - timedelta(hours=1)
    await session.execute(update(RefreshSession).values(password_confirmed_at=long_ago))
    await session.commit()
    response = await add_address(accountant, random_address())
    assert response.json()["code"] == "password_confirmation_required"


async def test_address_and_code_stay_private(
    accountant: AsyncClient,
    employee_id: uuid.UUID,
    transfers: list[SendRequest],
    session: AsyncSession,
    caplog: pytest.LogCaptureFixture,
) -> None:
    address = random_address()
    with caplog.at_level(logging.INFO):
        await verify_address(accountant, transfers, address)
    assert address not in caplog.text
    assert f"code {transfers[0].memo}" not in caplog.text
    rows = str((await session.execute(text("SELECT * FROM employee_address"))).all())
    assert address not in rows and "$argon2" in rows

    actions = list(
        await session.scalars(select(JournalEntry.action).order_by(JournalEntry.created_at))
    )
    assert actions[-2:] == ["address.check_requested", "address.verified"]
