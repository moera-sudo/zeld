# SPDX-License-Identifier: AGPL-3.0-or-later
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from tests.helpers import company_body, new_setup_code


def assert_plain_error(response, status: int, code: str) -> None:
    """The common error format without any detail about the fields."""
    assert response.status_code == status, response.text
    body = response.json()
    assert body["code"] == code and body["message"]
    assert "fields" not in body


async def test_login_never_tells_which_field_is_wrong(accountant: AsyncClient) -> None:
    wrong = await accountant.post("/api/auth/login", json={"login": "nobody", "password": "x" * 12})
    for body in ({"login": "acc"}, {"login": "", "password": ""}, {"password": "p" * 500}, {}):
        malformed = await accountant.post("/api/auth/login", json=body)
        # **Important: a malformed request looks exactly like wrong credentials
        assert_plain_error(malformed, wrong.status_code, "invalid_credentials")
        assert malformed.json() == wrong.json()


async def test_codes_and_tokens_are_not_explained(
    client: AsyncClient, session_factory: async_sessionmaker[AsyncSession]
) -> None:
    await new_setup_code(session_factory)
    bad_code = await client.post("/api/setup/company", json=company_body("?" * 200))
    assert_plain_error(bad_code, 403, "wrong_setup_code")

    for token in ("", "x" * 1000):
        started = await client.post("/api/invites/start", json={"token": token})
        assert_plain_error(started, 410, "invalid_invite")


async def test_form_fields_are_still_explained(
    client: AsyncClient, session_factory: async_sessionmaker[AsyncSession]
) -> None:
    code = await new_setup_code(session_factory)
    response = await client.post("/api/setup/company", json=company_body(code, password="short"))
    assert response.status_code == 422
    body = response.json()
    assert body["code"] == "validation_error"
    [field] = body["fields"]
    assert field["field"] == "body.password"
    assert not field["message"].startswith("Value error")


async def test_unknown_route_uses_the_common_format(client: AsyncClient) -> None:
    response = await client.get("/api/no-such-thing")
    assert_plain_error(response, 404, "not_found")
