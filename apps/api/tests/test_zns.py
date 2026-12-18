# SPDX-License-Identifier: AGPL-3.0-or-later
import json
import time
import uuid
from datetime import timedelta

import httpx
import pytest
from httpx import AsyncClient
from sqlalchemy import select, text, update
from sqlalchemy.ext.asyncio import AsyncSession

from src.features.payouts.models import Payout
from src.features.team.models import Company, EmployeeAddress
from src.features.zns.config import ZnsSettings
from src.features.zns.exceptions import InvalidZnsNameError, ZnsUnavailableError
from src.features.zns.resolver import HttpZnsResolver, MockZnsResolver, normalize_name
from src.wallet.mock_chain import random_address
from src.wallet.schemas import SendRequest
from tests.payroll_helpers import (
    FixedRates,
    PaidEmployee,
    RecordingNotifier,
    add_paid_employee,
    approve_period,
    as_accountant,
    as_employee,
    complete_period,
    mine,
    process,
)


async def allow_new_transfer(session: AsyncSession) -> None:
    """Move address checks to the past, so the cooldown of test transfers has passed."""
    await session.execute(
        update(EmployeeAddress).values(created_at=EmployeeAddress.created_at - timedelta(minutes=2))
    )
    await session.commit()


async def link(client: AsyncClient, name: str) -> httpx.Response:
    return await client.put("/api/employee/zns", json={"name": name})


async def confirm_code(client: AsyncClient, transfers: list[SendRequest]) -> None:
    response = await client.post("/api/employee/address/confirm", json={"code": transfers[-1].memo})
    assert response.status_code == 200, response.text


def sent_to(transfers: list[SendRequest], period_id: str, person: PaidEmployee) -> set[str]:
    """Recipients of the payout. A refused attempt is repeated with exactly the same data."""
    key = f"salary:{person.employee.id}:{period_id}"
    return {request.to for request in transfers if request.idempotency_key == key}


async def payout_state(session: AsyncSession, person: PaidEmployee, period_id: str) -> tuple:
    payout = await session.scalar(
        select(Payout)
        .where(Payout.employee_id == person.employee.id, Payout.period_id == uuid.UUID(period_id))
        .execution_options(populate_existing=True)
    )
    assert payout is not None
    return payout.status.value, payout.error_code


async def test_name_of_the_verified_address_is_active_at_once(
    accountant: AsyncClient,
    session: AsyncSession,
    company: Company,
    zns: MockZnsResolver,
    transfers: list[SendRequest],
) -> None:
    alice = await add_paid_employee(session, company, "alice")
    zns.register("alice", alice.address)
    await as_employee(accountant, alice)

    response = await link(accountant, "  Alice ")
    assert response.status_code == 200, response.text
    body = response.json()
    assert (body["name"], body["status"], body["test_transfer_sent"]) == ("alice", "active", False)
    assert body["address"] == alice.address
    assert transfers == []
    assert (await accountant.get("/api/employee/zns")).json()["status"] == "active"


async def test_new_address_of_a_name_needs_the_test_transfer(
    accountant: AsyncClient,
    session: AsyncSession,
    company: Company,
    zns: MockZnsResolver,
    transfers: list[SendRequest],
) -> None:
    alice = await add_paid_employee(session, company, "alice")
    await allow_new_transfer(session)
    new_address = random_address()
    zns.register("alice", new_address)
    await as_employee(accountant, alice)

    assert (await link(accountant, "bad name!")).json()["code"] == "invalid_zns_name"
    missing = await link(accountant, "nobody")
    assert (missing.status_code, missing.json()["code"]) == (404, "zns_name_not_found")

    body = (await link(accountant, "alice")).json()
    assert (body["status"], body["test_transfer_sent"]) == ("pending", True)
    assert transfers[-1].to == new_address
    assert (await accountant.get("/api/employee/me")).json()["status"] == "pending_verification"

    await confirm_code(accountant, transfers)
    assert (await accountant.get("/api/employee/zns")).json()["status"] == "active"
    assert (await accountant.get("/api/employee/address")).json()["address"] == new_address


async def test_zns_change_pauses_payouts_and_approved_period_keeps_its_address(
    accountant: AsyncClient,
    session: AsyncSession,
    company: Company,
    rates: FixedRates,
    zns: MockZnsResolver,
    notifier: RecordingNotifier,
    transfers: list[SendRequest],
) -> None:
    alice = await add_paid_employee(session, company, "alice", priority=1)
    bob = await add_paid_employee(session, company, "bob", priority=2)
    zns.register("alice", alice.address)
    await as_employee(accountant, alice)
    assert (await link(accountant, "alice")).json()["status"] == "active"

    await as_accountant(accountant)
    approved_before = await approve_period(accountant, "2026-11-01", "2026-11-30")

    # The name now points to another wallet
    new_address = random_address()
    zns.register("alice", new_address)
    refreshed = await accountant.post("/api/zns/refresh")
    assert refreshed.json() == {"checked": 1, "changed": 1, "failed": 0}
    bindings = (await accountant.get("/api/zns/bindings")).json()
    assert [(item["employee_id"], item["status"]) for item in bindings] == [
        (str(alice.employee.id), "changed")
    ]
    assert "address" not in bindings[0]
    assert (bindings[0]["problem"]["code"], bindings[0]["problem"]["resolution"]) == (
        "changed",
        "employee",
    )

    # Alice waits, Bob is paid: the pause does not block the queue
    await process(accountant, approved_before)
    await mine(accountant, 10)
    body = await process(accountant, approved_before)
    assert body["period"]["status"] == "processing"
    assert await payout_state(session, alice, approved_before) == (
        "pending",
        "zns_address_changed",
    )
    assert await payout_state(session, bob, approved_before) == ("confirmed", None)
    assert sent_to(transfers, approved_before, alice) == set()

    # Alice confirms the new address of her name
    await allow_new_transfer(session)
    await as_employee(accountant, alice)
    mine_binding = (await accountant.get("/api/employee/zns")).json()
    assert (mine_binding["status"], mine_binding["problem"]["resolution"]) == (
        "changed",
        "employee",
    )
    # The cabinet tells Alice why her salary waits, without internal fields
    [waiting] = [
        item
        for item in (await accountant.get("/api/employee/payouts")).json()
        if item["status"] == "pending"
    ]
    assert "error_code" not in waiting
    assert (waiting["problem"]["code"], waiting["problem"]["resolution"]) == (
        "zns_address_changed",
        "employee",
    )
    reverified = await accountant.post("/api/employee/zns/reverify")
    assert reverified.status_code == 200, reverified.text
    assert reverified.json()["test_transfer_sent"] is True
    assert transfers[-1].to == new_address
    await confirm_code(accountant, transfers)
    active = (await accountant.get("/api/employee/zns")).json()
    assert (active["status"], active["problem"]) == ("active", None)

    # **Important: the period approved before the change is paid to the approved address
    await as_accountant(accountant)
    await complete_period(accountant, approved_before)
    assert sent_to(transfers, approved_before, alice) == {alice.address}

    approved_after = await approve_period(accountant, "2026-12-01", "2026-12-31")
    await complete_period(accountant, approved_after)
    assert sent_to(transfers, approved_after, alice) == {new_address}

    texts = " ".join(notifier.messages)
    assert "ZNS name of 1 employee(s)" in texts
    assert "wait for employees to confirm their addresses" in texts
    for secret in (alice.address, new_address, "alice", "100"):
        assert secret not in texts


async def test_address_change_after_approval_waits_and_keeps_the_approved_address(
    accountant: AsyncClient,
    session: AsyncSession,
    company: Company,
    rates: FixedRates,
    transfers: list[SendRequest],
) -> None:
    alice = await add_paid_employee(session, company, "alice")
    period_id = await approve_period(accountant, "2026-11-01", "2026-11-30")

    await allow_new_transfer(session)
    await as_employee(accountant, alice)
    new_address = random_address()
    changed = await accountant.post("/api/employee/address", json={"address": new_address})
    assert changed.status_code == 201, changed.text

    await as_accountant(accountant)
    await process(accountant, period_id)
    assert await payout_state(session, alice, period_id) == ("pending", "address_check_pending")

    await as_employee(accountant, alice)
    await confirm_code(accountant, transfers)
    await as_accountant(accountant)
    await complete_period(accountant, period_id)
    assert sent_to(transfers, period_id, alice) == {alice.address}


async def test_released_name_pauses_until_a_new_name_is_linked(
    accountant: AsyncClient,
    session: AsyncSession,
    company: Company,
    zns: MockZnsResolver,
) -> None:
    alice = await add_paid_employee(session, company, "alice")
    zns.register("alice", alice.address)
    await as_employee(accountant, alice)
    await link(accountant, "alice")

    zns.release("alice")
    await as_accountant(accountant)
    assert (await accountant.post("/api/zns/refresh")).json()["changed"] == 1
    await as_employee(accountant, alice)
    binding = (await accountant.get("/api/employee/zns")).json()
    assert (binding["status"], binding["address"]) == ("changed", None)
    assert (await accountant.post("/api/employee/zns/reverify")).status_code == 404

    zns.register("alice-new", alice.address)
    assert (await link(accountant, "alice-new")).json()["status"] == "active"


async def test_unreachable_indexer_changes_nothing(
    accountant: AsyncClient,
    session: AsyncSession,
    company: Company,
    zns: MockZnsResolver,
) -> None:
    alice = await add_paid_employee(session, company, "alice")
    zns.register("alice", alice.address)
    await as_employee(accountant, alice)
    await link(accountant, "alice")

    zns.unavailable = True
    await as_accountant(accountant)
    assert (await accountant.post("/api/zns/refresh")).json() == {
        "checked": 0,
        "changed": 0,
        "failed": 1,
    }
    await as_employee(accountant, alice)
    assert (await accountant.get("/api/employee/zns")).json()["status"] == "active"
    unavailable = await accountant.post("/api/employee/zns/reverify")
    assert (unavailable.status_code, unavailable.json()["code"]) == (503, "zns_unavailable")


async def test_zns_access_and_unlink(
    accountant: AsyncClient,
    session: AsyncSession,
    company: Company,
    zns: MockZnsResolver,
) -> None:
    alice = await add_paid_employee(session, company, "alice")
    zns.register("alice", alice.address)
    assert (await link(accountant, "alice")).status_code == 403

    await as_employee(accountant, alice)
    assert (await accountant.get("/api/employee/zns")).status_code == 404
    assert (await accountant.post("/api/zns/refresh")).status_code == 403
    assert (await accountant.get("/api/zns/bindings")).status_code == 403
    await link(accountant, "alice")

    raw = str((await session.execute(text("SELECT * FROM zns_binding"))).all())
    assert "alice" not in raw and alice.address not in raw

    assert (await accountant.delete("/api/employee/zns")).status_code == 204
    assert (await accountant.get("/api/employee/zns")).status_code == 404
    assert (await accountant.get("/api/employee/address")).json()["address"] == alice.address


async def test_dev_endpoints_of_the_mock(accountant: AsyncClient) -> None:
    # The app runs with the mock ZNS in tests, its names are set through the API
    address = random_address()
    response = await accountant.put("/api/dev/zns/dev-name", json={"address": address})
    assert response.status_code == 204
    assert (await accountant.delete("/api/dev/zns/dev-name")).status_code == 204


def test_names_are_normalized() -> None:
    assert normalize_name(" Alice.ZEC ") == "alice"
    assert normalize_name("bob.zcash") == "bob"
    assert normalize_name("team.lead") == "team.lead"
    for bad in ("", "a b", "../etc", "-alice", "x" * 70, ".zec"):
        with pytest.raises(InvalidZnsNameError):
            normalize_name(bad)


def _indexer(names: list[dict], *, status: dict | None = None, page_limit: int = 2):
    """A JSON-RPC indexer with list_names pages, records the requests."""
    requests: list[dict] = []

    def handler(request: httpx.Request) -> httpx.Response:
        body = json.loads(request.content)
        requests.append(body)
        if body["method"] == "status":
            return httpx.Response(200, json={"result": status or {"synced": True}})
        offset, limit = body["params"]["offset"], min(body["params"]["limit"], page_limit)
        page = {"items": names[offset : offset + limit], "total": len(names)}
        return httpx.Response(200, json={"jsonrpc": "2.0", "id": 1, "result": page})

    return httpx.MockTransport(handler), requests


async def test_http_resolver_searches_the_downloaded_list() -> None:
    future = str(int(time.time()) + 86400)
    names = [
        {"name": "alice", "address": "utest1alice", "expires_at": future},
        {"name": "bob", "address": "utest1bob", "expires_at": future},
        {"name": "old", "address": "utest1old", "expires_at": "1000"},
        {"name": "carol", "address": "utest1carol", "expires_at": future},
        {"name": "broken"},
    ]
    transport, requests = _indexer(names)
    resolver = HttpZnsResolver(ZnsSettings(zns_indexer_url="https://indexer.test/zns"), transport)
    assert await resolver.resolve("alice") == "utest1alice"
    assert await resolver.resolve("carol") == "utest1carol"
    assert await resolver.resolve("old") is None
    assert await resolver.resolve("nobody") is None
    methods = [request["method"] for request in requests]
    # One status and three pages, the second lookup uses the cache
    assert methods == ["status", "list_names", "list_names", "list_names"]
    # **Important: the looked up name never leaves the server
    assert "alice" not in json.dumps(requests)


async def test_http_resolver_refuses_untrusted_answers() -> None:
    settings = ZnsSettings(
        zns_indexer_url="https://indexer.test/zns", zns_registry_viewing_key="uviewtest1right"
    )
    transport, _ = _indexer([], status={"synced": True, "viewing_key": "uviewtest1other"})
    with pytest.raises(ZnsUnavailableError):
        await HttpZnsResolver(settings, transport).resolve("alice")

    for answer in (
        httpx.Response(500),
        httpx.Response(200, text="<html>"),
        httpx.Response(200, json={"error": {"code": -32601}}),
    ):
        broken = httpx.MockTransport(lambda request, answer=answer: answer)
        with pytest.raises(ZnsUnavailableError):
            await HttpZnsResolver(ZnsSettings(), broken).resolve("alice")

    def refuse(request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("down")

    with pytest.raises(ZnsUnavailableError):
        await HttpZnsResolver(ZnsSettings(), httpx.MockTransport(refuse)).resolve("alice")
