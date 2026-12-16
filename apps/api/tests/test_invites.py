# SPDX-License-Identifier: AGPL-3.0-or-later
import asyncio
import logging
import uuid
from datetime import UTC, datetime, timedelta

import pytest
from httpx import AsyncClient, Response
from sqlalchemy import select, text, update
from sqlalchemy.ext.asyncio import AsyncSession

from src.features.invites.models import Invite
from src.features.journal.models import JournalEntry
from tests import factories
from tests.helpers import (
    EMPLOYEE_PASSWORD,
    LOGIN,
    add_employee,
    create_invite_token,
    register_employee,
    sign_in,
    start_invite,
)


async def start(client: AsyncClient, token: str) -> Response:
    return await client.post("/api/invites/start", json={"token": token})


async def register(client: AsyncClient, token: str, login: str = "employee") -> Response:
    body = {"registration_token": token, "login": login, "password": EMPLOYEE_PASSWORD}
    return await client.post("/api/invites/register", json=body)


async def reset_password(client: AsyncClient, token: str, password: str) -> Response:
    body = {"registration_token": token, "password": password}
    return await client.post("/api/invites/reset-password", json=body)


def assert_invalid(response: Response) -> None:
    assert (response.status_code, response.json()["code"]) == (410, "invalid_invite")


async def test_registration(accountant: AsyncClient) -> None:
    employee_id = await add_employee(accountant)
    # The host comes from the settings even when the request has another one
    created = await accountant.post(
        f"/api/team/employees/{employee_id}/invite", headers={"Host": "evil.test"}
    )
    assert created.json()["url"].startswith("http://zeld.test/invite#")
    assert created.json()["purpose"] == "registration"
    assert created.headers["Cache-Control"] == "no-store"

    started = await start(accountant, created.json()["url"].partition("#")[2])
    body = started.json()
    assert (body["company_name"], body["login"], body["expires_in"]) == ("Acme", None, 1800)
    registered = await register(accountant, body["registration_token"])
    assert registered.status_code == 201

    team = (await accountant.get("/api/team/employees")).json()
    assert team[0]["status"] == "pending_verification"
    assert (await sign_in(accountant, "employee", EMPLOYEE_PASSWORD)).is_success
    assert (await accountant.get("/api/auth/me")).json()["role"] == "employee"
    assert (await accountant.get("/api/employee/me")).json()["full_name"] == "Test Person"


async def test_link_works_once(accountant: AsyncClient) -> None:
    token = await create_invite_token(accountant, await add_employee(accountant))
    responses = await asyncio.gather(*(start(accountant, token) for _ in range(4)))
    assert sorted(response.status_code for response in responses) == [200, 410, 410, 410]
    assert_invalid(await start(accountant, token))


async def test_form_works_once(accountant: AsyncClient) -> None:
    token = await start_invite(accountant, await add_employee(accountant))
    responses = await asyncio.gather(
        *(register(accountant, token, f"employee{number}") for number in range(3))
    )
    assert sorted(response.status_code for response in responses) == [201, 410, 410]


async def test_expired_link_and_form(accountant: AsyncClient, session: AsyncSession) -> None:
    employee_id = await add_employee(accountant)
    past = datetime.now(UTC) - timedelta(seconds=1)
    token = await create_invite_token(accountant, employee_id)
    await session.execute(update(Invite).values(expires_at=past))
    await session.commit()
    assert_invalid(await start(accountant, token))

    registration_token = await start_invite(accountant, employee_id)
    await session.execute(update(Invite).values(registration_expires_at=past))
    await session.commit()
    assert_invalid(await register(accountant, registration_token))


async def test_new_link_replaces_the_old_one(accountant: AsyncClient) -> None:
    employee_id = await add_employee(accountant)
    old_link = await create_invite_token(accountant, employee_id)
    old_form = await start_invite(accountant, employee_id)
    assert_invalid(await start(accountant, old_link))
    new_link = await create_invite_token(accountant, employee_id)
    assert_invalid(await register(accountant, old_form))
    assert (await start(accountant, new_link)).is_success


async def test_wrong_tokens(accountant: AsyncClient) -> None:
    link = await create_invite_token(accountant, await add_employee(accountant))
    assert_invalid(await start(accountant, "wrong"))
    # The link itself is not enough for the form
    assert_invalid(await register(accountant, link))
    assert_invalid(await reset_password(accountant, link, EMPLOYEE_PASSWORD))


async def test_taken_login_does_not_spoil_the_form(accountant: AsyncClient) -> None:
    token = await start_invite(accountant, await add_employee(accountant))
    taken = await register(accountant, token, LOGIN)
    assert (taken.status_code, taken.json()["code"]) == (409, "login_taken")
    assert (await register(accountant, token)).status_code == 201


async def test_one_login_for_two_simultaneous_forms(accountant: AsyncClient) -> None:
    tokens = [await start_invite(accountant, await add_employee(accountant)) for _ in range(2)]
    responses = await asyncio.gather(*(register(accountant, token) for token in tokens))
    assert sorted(response.status_code for response in responses) == [201, 409]


async def test_password_reset(accountant: AsyncClient) -> None:
    employee_id = await add_employee(accountant)
    accountant_token = accountant.headers["Authorization"]
    await register_employee(accountant, employee_id)
    employee_token = accountant.headers["Authorization"]

    accountant.headers["Authorization"] = accountant_token
    link = await create_invite_token(accountant, employee_id)
    started = (await start(accountant, link)).json()
    assert (started["purpose"], started["login"]) == ("password_reset", "employee")
    form = started["registration_token"]
    assert_invalid(await register(accountant, form, "second"))
    assert (await reset_password(accountant, form, "new-password-123")).is_success
    assert_invalid(await reset_password(accountant, form, "new-password-456"))

    # Old sessions and the old password stop working
    accountant.headers["Authorization"] = employee_token
    assert (await accountant.get("/api/auth/me")).status_code == 401
    assert (await sign_in(accountant, "employee", EMPLOYEE_PASSWORD)).status_code == 401
    assert (await sign_in(accountant, "employee", "new-password-123")).is_success


async def test_setup_must_be_finished(new_company: AsyncClient) -> None:
    employee_id = await add_employee(new_company)
    response = await new_company.post(f"/api/team/employees/{employee_id}/invite")
    assert (response.status_code, response.json()["code"]) == (409, "public_url_missing")


async def test_access(accountant: AsyncClient, session: AsyncSession) -> None:
    other_company = await factories.create_company(session, "Other")
    stranger = await factories.create_employee(session, other_company)
    for employee_id in (stranger.id, uuid.uuid4()):
        response = await accountant.post(f"/api/team/employees/{employee_id}/invite")
        assert (response.status_code, response.json()["code"]) == (404, "employee_not_found")

    employee_id = await add_employee(accountant)
    await register_employee(accountant, employee_id)
    url = f"/api/team/employees/{employee_id}/invite"
    assert (await accountant.post(url)).json()["code"] == "accountant_only"
    accountant.headers.pop("Authorization")
    assert (await accountant.post(url)).status_code == 401


async def test_tokens_are_not_stored_or_logged(
    accountant: AsyncClient, session: AsyncSession, caplog: pytest.LogCaptureFixture
) -> None:
    employee_id = await add_employee(accountant)
    with caplog.at_level(logging.DEBUG):
        link = await create_invite_token(accountant, employee_id)
        form = (await start(accountant, link)).json()["registration_token"]
        rows = str((await session.execute(text("SELECT * FROM invite"))).all())
        await register(accountant, form)
    for secret in (link, form, EMPLOYEE_PASSWORD):
        assert secret not in caplog.text
        assert secret not in rows
    actions = list(
        await session.scalars(select(JournalEntry.action).order_by(JournalEntry.created_at))
    )
    assert actions[-3:] == ["invite.created", "invite.used", "employee.registered"]
