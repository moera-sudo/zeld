# SPDX-License-Identifier: AGPL-3.0-or-later
import asyncio
import logging
import ssl

import httpx
import pytest
from httpx import AsyncClient
from sqlalchemy import func, select, text
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from src.cli import get_server_status
from src.config.settings import Environment, get_settings
from src.features.journal.models import JournalEntry
from src.features.setup import router as setup_router
from src.features.setup.constants import ConnectionProblem
from src.features.setup.service import issue_setup_code
from src.features.setup.utils import is_local_url, probe_public_url
from src.features.team.models import Company
from src.models import Base
from src.wallet.mock import MockFault, MockWalletClient
from tests.factories import create_employee_user
from tests.helpers import (
    LOGIN,
    PASSWORD,
    SETTINGS,
    WALLET_PASSWORD,
    company_body,
    create_company,
    finish_setup,
    new_setup_code,
    sign_in,
)

Factory = async_sessionmaker[AsyncSession]


async def step(client: AsyncClient) -> str:
    return (await client.get("/api/setup/status")).json()["step"]


async def test_whole_wizard(client: AsyncClient, session_factory: Factory) -> None:
    assert await step(client) == "company"
    await create_company(client, await new_setup_code(session_factory))
    assert await step(client) == "wallet"

    connection = (await client.get("/api/setup/connection")).json()
    assert connection["connected"] and connection["network"] == "testnet"

    created = await client.post("/api/setup/wallet", json={"password": WALLET_PASSWORD})
    assert created.status_code == 201
    assert created.headers["cache-control"] == "no-store"
    assert await step(client) == "seed_confirmation"
    # The page was closed, the seed phrase is lost, the accountant starts this step again
    again = await client.post("/api/setup/wallet", json={"password": WALLET_PASSWORD})
    seed = again.json()["seed_phrase"]
    assert len(seed) == 24 and seed != created.json()["seed_phrase"]

    wrong = {"1": "wrong", "2": seed[1], "3": seed[2]}
    response = await client.post("/api/setup/wallet/confirm", json={"words": wrong})
    assert response.json()["code"] == "wrong_seed_words"
    few = await client.post("/api/setup/wallet/confirm", json={"words": {"1": seed[0]}})
    assert few.status_code == 422
    right = {str(number + 1): f" {seed[number].upper()} " for number in range(3)}
    response = await client.post("/api/setup/wallet/confirm", json={"words": right})
    assert response.status_code == 204
    assert await step(client) == "settings"

    response = await client.post("/api/setup/complete", json=SETTINGS)
    assert (
        response.json()
        == {
            "company_name": "Acme",
            "currency": "USD",
            "timezone": "Asia/Almaty",
        }
        | SETTINGS
    )
    assert await step(client) == "completed"


async def test_code_is_printed_on_start(
    client: AsyncClient, caplog: pytest.LogCaptureFixture
) -> None:
    from src.main import app, lifespan

    with caplog.at_level(logging.WARNING):
        async with lifespan(app):
            pass
    [message] = [r.getMessage() for r in caplog.records if "setup code" in r.getMessage()]
    code = message.rsplit(": ", 1)[1]
    response = await client.post("/api/setup/company", json=company_body(code.lower()))
    assert response.status_code == 201


async def test_wrong_and_outdated_codes(client: AsyncClient, session_factory: Factory) -> None:
    outdated = await new_setup_code(session_factory)
    await new_setup_code(session_factory)
    for code in (outdated, "", "ABCD-ABCD-ABCD-ABCD"):
        response = await client.post("/api/setup/company", json=company_body(code))
        assert (response.status_code, response.json()["code"]) == (403, "wrong_setup_code")
    assert await step(client) == "company"


async def test_only_one_company_is_created(
    client: AsyncClient, session_factory: Factory, session: AsyncSession
) -> None:
    code = await new_setup_code(session_factory)
    responses = await asyncio.gather(
        *(
            client.post("/api/setup/company", json=company_body(code, login=f"login{number}"))
            for number in range(4)
        )
    )
    assert sorted(response.status_code for response in responses) == [201, 409, 409, 409]
    assert await session.scalar(select(func.count()).select_from(Company)) == 1
    assert await issue_setup_code(session) is None


@pytest.mark.parametrize(
    "changes",
    [
        {"password": "short"},
        {"password": " " * 12},
        {"timezone": "Mars/Base"},
        {"currency": "EUR"},
        {"company_name": "  "},
        {"login": "with space"},
    ],
)
async def test_invalid_company(
    client: AsyncClient, session_factory: Factory, changes: dict[str, str]
) -> None:
    body = company_body(await new_setup_code(session_factory), **changes)
    assert (await client.post("/api/setup/company", json=body)).status_code == 422


async def test_steps_cannot_be_skipped(new_company: AsyncClient) -> None:
    words = {"words": {"1": "a", "2": "b", "3": "c"}}
    for path, body in (("wallet/confirm", words), ("complete", SETTINGS)):
        response = await new_company.post(f"/api/setup/{path}", json=body)
        assert (response.status_code, response.json()["code"]) == (409, "wrong_setup_step")


async def test_wallet_password_must_differ(new_company: AsyncClient) -> None:
    response = await new_company.post("/api/setup/wallet", json={"password": PASSWORD})
    assert (response.status_code, response.json()["code"]) == (422, "same_password")
    assert await step(new_company) == "wallet"


async def test_import(new_company: AsyncClient) -> None:
    body = {"seed_phrase": "one two", "password": WALLET_PASSWORD}
    response = await new_company.post("/api/setup/wallet/import", json=body)
    assert response.json()["code"] == "invalid_seed"
    body["seed_phrase"] = " Word\n" * 24
    response = await new_company.post("/api/setup/wallet/import", json=body)
    assert response.status_code == 204
    assert await step(new_company) == "settings"


async def test_wizard_is_closed_after_completion(accountant: AsyncClient) -> None:
    for path, body in (
        ("company", company_body("ABCD")),
        ("wallet", {"password": WALLET_PASSWORD}),
        ("wallet/import", {"seed_phrase": "a", "password": WALLET_PASSWORD}),
        ("wallet/confirm", {"words": {"1": "a", "2": "b", "3": "c"}}),
        ("complete", SETTINGS),
    ):
        response = await accountant.post(f"/api/setup/{path}", json=body)
        assert (response.status_code, response.json()["code"]) == (409, "setup_completed"), path


async def test_wallet_failure_does_not_break_the_wizard(new_company: AsyncClient) -> None:
    await new_company.post("/api/dev/wallet/faults", json={"fault": "unavailable"})
    response = await new_company.post("/api/setup/wallet", json={"password": WALLET_PASSWORD})
    assert (response.status_code, response.json()["code"]) == (503, "wallet_unavailable")
    await finish_setup(new_company)


async def test_access(accountant: AsyncClient, session: AsyncSession) -> None:
    protected = [
        ("GET", "/api/setup/connection", None),
        ("POST", "/api/setup/wallet", {"password": WALLET_PASSWORD}),
        ("POST", "/api/setup/complete", SETTINGS),
        ("GET", "/api/settings", None),
        ("PATCH", "/api/settings", {}),
        ("POST", "/api/settings/check-url", {"public_url": "http://localhost"}),
        ("GET", "/api/account", None),
        ("GET", "/api/account/address", None),
        ("POST", "/api/account/payment-link", {"amount_zat": 1}),
        ("POST", "/api/account/unlock", {"password": "x"}),
        ("POST", "/api/account/lock", None),
    ]
    await create_employee_user(session, "employee", "employee-password")
    await sign_in(accountant, "employee", "employee-password")
    for method, path, body in protected:
        response = await accountant.request(method, path, json=body)
        assert (response.status_code, response.json()["code"]) == (403, "accountant_only"), path
    accountant.headers.pop("Authorization")
    for method, path, body in protected:
        assert (await accountant.request(method, path, json=body)).status_code == 401, path


async def test_secrets_are_not_stored_or_logged(
    client: AsyncClient,
    session_factory: Factory,
    session: AsyncSession,
    caplog: pytest.LogCaptureFixture,
) -> None:
    with caplog.at_level(logging.DEBUG):
        await create_company(client, await new_setup_code(session_factory))
        created = await client.post("/api/setup/wallet", json={"password": WALLET_PASSWORD})
        seed = created.json()["seed_phrase"]
        words = {str(number): seed[number - 1] for number in range(1, 25)}
        await client.post("/api/setup/wallet/confirm", json={"words": words})
        await client.post("/api/setup/complete", json=SETTINGS)
        await client.post("/api/account/unlock", json={"password": WALLET_PASSWORD})
        address = (await client.get("/api/account/address")).json()["address"]
    dump = caplog.text
    for table in Base.metadata.sorted_tables:
        dump += str((await session.execute(text(f'SELECT * FROM "{table.name}"'))).all())  # noqa: S608
    for secret in (PASSWORD, WALLET_PASSWORD, address, " ".join(seed), str(seed)):
        assert secret not in dump
    actions = (await session.scalars(select(JournalEntry.action))).all()
    assert {"company.created", "wallet.created", "setup.completed"} <= set(actions)
    assert LOGIN in dump


async def test_settings(accountant: AsyncClient, monkeypatch: pytest.MonkeyPatch) -> None:
    changes = {"public_url": " HTTPS://Zeld.Company.Example:8443/ ", "payout_day": 28}
    updated = (await accountant.patch("/api/settings", json=changes)).json()
    assert updated["public_url"] == "https://zeld.company.example:8443"
    assert (updated["payout_day"], updated["company_name"]) == (28, "Acme")
    assert (await accountant.get("/api/settings")).json() == updated

    for bad in (
        {"payout_day": 29},
        {"public_url": "ftp://host"},
        {"public_url": "https://user:pass@host"},
        {"public_url": "https://host/path"},
        {"public_url": "https://host:99999"},
        {"public_url": "host"},
    ):
        assert (await accountant.patch("/api/settings", json=bad)).status_code == 422, bad

    monkeypatch.setattr(get_settings(), "environment", Environment.PRODUCTION)
    response = await accountant.patch("/api/settings", json={"public_url": "http://host"})
    assert response.json()["code"] == "insecure_url"


async def test_check_url(accountant: AsyncClient, monkeypatch: pytest.MonkeyPatch) -> None:
    async def unreachable(url: str) -> ConnectionProblem:
        assert url == "http://localhost:8000"
        return ConnectionProblem.UNREACHABLE

    monkeypatch.setattr(setup_router, "probe_public_url", unreachable)
    body = {"public_url": "http://localhost:8000/"}
    response = await accountant.post("/api/settings/check-url", json=body)
    assert response.json() == {
        "public_url": "http://localhost:8000",
        "reachable": False,
        "problem": "unreachable",
        "https": False,
        "local_only": True,
    }


def _raise_certificate_error(request: httpx.Request) -> httpx.Response:
    raise httpx.ConnectError("tls") from ssl.SSLCertVerificationError("self-signed")


def _raise_connect_error(request: httpx.Request) -> httpx.Response:
    raise httpx.ConnectError("refused")


@pytest.mark.parametrize(
    ("handler", "expected"),
    [
        (lambda request: httpx.Response(200, json={"network": "testnet"}), None),
        (lambda request: httpx.Response(200, text="<html>"), ConnectionProblem.NOT_ZELD),
        (lambda request: httpx.Response(200, json=[]), ConnectionProblem.NOT_ZELD),
        (
            lambda request: httpx.Response(302, headers={"Location": "http://internal"}),
            ConnectionProblem.NOT_ZELD,
        ),
        (_raise_connect_error, ConnectionProblem.UNREACHABLE),
        (_raise_certificate_error, ConnectionProblem.CERTIFICATE),
    ],
)
async def test_probe(handler, expected) -> None:  # type: ignore[no-untyped-def]
    assert await probe_public_url("http://zeld.test", httpx.MockTransport(handler)) is expected


@pytest.mark.parametrize(
    ("url", "expected"),
    [
        ("http://localhost:8000", True),
        ("http://127.0.0.1", True),
        ("http://[::1]:8000", True),
        ("http://192.168.1.10", False),
        ("https://zeld.company.example", False),
    ],
)
def test_local_urls(url: str, expected: bool) -> None:
    assert is_local_url(url) is expected


async def test_server_status_for_the_admin_cli(session: AsyncSession) -> None:
    wallet = MockWalletClient()
    status = await get_server_status(session, wallet)
    assert status["setup_step"] == "company"
    assert status["wallet_error"] is None
    # Only health flags and heights, never balances or addresses
    assert set(status["wallet"]) == {  # type: ignore[arg-type]
        "network",
        "connected",
        "initialized",
        "locked",
        "synced",
        "chain_height",
        "scanned_height",
    }


async def test_server_status_when_the_wallet_is_down(session: AsyncSession) -> None:
    wallet = MockWalletClient()
    wallet.fail_next(MockFault.UNAVAILABLE)
    status = await get_server_status(session, wallet)
    assert status == {"setup_step": None, "wallet": None, "wallet_error": "wallet_unavailable"}
