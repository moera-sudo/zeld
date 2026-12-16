# SPDX-License-Identifier: AGPL-3.0-or-later
import asyncio
from datetime import UTC, datetime, timedelta

import jwt
import pytest
from fastapi import Depends, FastAPI
from httpx import ASGITransport, AsyncClient
from pydantic import SecretStr
from sqlalchemy import select, text, update
from sqlalchemy.ext.asyncio import AsyncSession

from src.cli import reset_accountant_password
from src.config.database import get_db
from src.dependencies import require_accountant, require_employee, require_recent_password
from src.exceptions import register_exception_handlers
from src.features.auth.config import auth_settings
from src.features.auth.models import LoginThrottle, RefreshSession, User
from src.features.journal.models import JournalEntry
from tests.factories import create_employee_user
from tests.helpers import LOGIN, PASSWORD, sign_in, use_token

REFRESH_COOKIE = auth_settings.refresh_cookie_name
EMPLOYEE, EMPLOYEE_PASSWORD = "employee", "employee-password"


def set_refresh(client: AsyncClient, value: str) -> None:
    client.cookies.clear()
    client.cookies.set(REFRESH_COOKIE, value, domain="test.local", path="/api/auth")


async def test_login_and_me(new_company: AsyncClient) -> None:
    new_company.headers.pop("Authorization")
    response = await sign_in(new_company, f"  {LOGIN.upper()} ")
    assert response.status_code == 200
    cookie = response.headers["set-cookie"]
    assert "HttpOnly" in cookie and "SameSite=strict" in cookie and "Path=/api/auth" in cookie
    assert response.headers["cache-control"] == "no-store"

    me = (await new_company.get("/api/auth/me")).json()
    assert (me["login"], me["role"], me["company"]["name"]) == (LOGIN, "accountant", "Acme")


async def test_wrong_password_and_unknown_login_look_the_same(new_company: AsyncClient) -> None:
    wrong = await sign_in(new_company, password="wrong")
    unknown = await sign_in(new_company, login="nobody")
    assert wrong.status_code == unknown.status_code == 401
    assert wrong.json() == unknown.json()


async def test_failed_attempts_lock_the_login(
    new_company: AsyncClient, session: AsyncSession
) -> None:
    # Parallel guesses must not slip through the limit
    responses = await asyncio.gather(*(sign_in(new_company, password="wrong") for _ in range(8)))
    assert sorted(response.status_code for response in responses) == [401] * 5 + [429] * 3

    locked = await sign_in(new_company)
    assert locked.status_code == 429
    assert 0 < int(locked.headers["Retry-After"]) <= 60

    past = datetime.now(UTC) - timedelta(seconds=1)
    await session.execute(update(LoginThrottle).values(locked_until=past))
    await session.commit()
    assert (await sign_in(new_company)).status_code == 200
    assert await session.scalar(select(LoginThrottle.login)) is None


async def test_disabled_user(new_company: AsyncClient, session: AsyncSession) -> None:
    await session.execute(update(User).values(is_active=False))
    await session.commit()
    assert (await new_company.get("/api/auth/me")).status_code == 401
    assert (await new_company.post("/api/auth/refresh")).status_code == 401
    assert (await sign_in(new_company)).status_code == 401


async def test_refresh_rotates_the_token(new_company: AsyncClient) -> None:
    old = new_company.cookies[REFRESH_COOKIE]
    response = await new_company.post("/api/auth/refresh")
    assert response.status_code == 200
    assert new_company.cookies[REFRESH_COOKIE] != old
    use_token(new_company, response)
    assert (await new_company.get("/api/auth/me")).status_code == 200


async def test_parallel_refresh_keeps_the_session(new_company: AsyncClient) -> None:
    responses = await asyncio.gather(*(new_company.post("/api/auth/refresh") for _ in range(2)))
    assert sorted(response.status_code for response in responses) == [200, 401]
    assert (await new_company.get("/api/auth/me")).status_code == 200


async def test_stolen_refresh_token_revokes_the_session(
    new_company: AsyncClient, session: AsyncSession
) -> None:
    stolen = new_company.cookies[REFRESH_COOKIE]
    await new_company.post("/api/auth/refresh")
    past = datetime.now(UTC) - timedelta(minutes=1)
    await session.execute(update(RefreshSession).values(rotated_at=past))
    await session.commit()

    set_refresh(new_company, stolen)
    assert (await new_company.post("/api/auth/refresh")).status_code == 401
    # The access token of the real user stops working too
    assert (await new_company.get("/api/auth/me")).status_code == 401


@pytest.mark.parametrize("token", ["", "garbage", "a.b", "00000000-0000-0000-0000-000000000000.x"])
async def test_bad_refresh_token(new_company: AsyncClient, token: str) -> None:
    set_refresh(new_company, token)
    response = await new_company.post("/api/auth/refresh")
    assert (response.status_code, response.json()["code"]) == (401, "session_expired")


async def test_logout_works_immediately(new_company: AsyncClient) -> None:
    assert (await new_company.post("/api/auth/logout")).status_code == 204
    assert REFRESH_COOKIE not in new_company.cookies
    assert (await new_company.get("/api/auth/me")).status_code == 401
    assert (await new_company.post("/api/auth/logout")).status_code == 204


async def test_expired_session(new_company: AsyncClient, session: AsyncSession) -> None:
    await session.execute(update(RefreshSession).values(expires_at=datetime.now(UTC)))
    await session.commit()
    assert (await new_company.get("/api/auth/me")).status_code == 401
    assert (await new_company.post("/api/auth/refresh")).status_code == 401


async def test_forged_access_tokens(new_company: AsyncClient) -> None:
    token = new_company.headers["Authorization"].removeprefix("Bearer ")
    claims = jwt.decode(token, options={"verify_signature": False})
    secret = auth_settings.jwt_secret.get_secret_value()
    forged = [
        jwt.encode(claims, "another-secret-" * 4, "HS256"),
        jwt.encode(claims, None, "none"),
        jwt.encode(claims | {"exp": 1}, secret, "HS256"),
        jwt.encode({key: claims[key] for key in ("sub", "sid")}, secret, "HS256"),
        "garbage",
    ]
    for value in forged:
        new_company.headers["Authorization"] = f"Bearer {value}"
        assert (await new_company.get("/api/auth/me")).status_code == 401
    new_company.headers.pop("Authorization")
    assert (await new_company.get("/api/auth/me")).status_code == 401


@pytest.fixture
async def guarded(new_company: AsyncClient, session: AsyncSession):  # type: ignore[no-untyped-def]
    """Small application that shows how features use the role dependencies."""
    await create_employee_user(session, EMPLOYEE, EMPLOYEE_PASSWORD)
    app = FastAPI()
    register_exception_handlers(app)
    app.dependency_overrides[get_db] = lambda: session

    @app.get("/accountant", dependencies=[Depends(require_accountant)])
    async def accountant_only() -> None: ...

    @app.get("/employee", dependencies=[Depends(require_employee)])
    async def employee_only() -> None: ...

    @app.get("/sensitive", dependencies=[Depends(require_recent_password)])
    async def sensitive() -> None: ...

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        yield client


async def test_roles(guarded: AsyncClient, new_company: AsyncClient) -> None:
    async def statuses() -> list[int]:
        headers = {"Authorization": new_company.headers["Authorization"]}
        paths = ("/accountant", "/employee")
        return [(await guarded.get(path, headers=headers)).status_code for path in paths]

    assert await statuses() == [200, 403]
    await sign_in(new_company, EMPLOYEE, EMPLOYEE_PASSWORD)
    assert await statuses() == [403, 200]


async def test_sensitive_action_needs_recent_password(
    guarded: AsyncClient, new_company: AsyncClient, session: AsyncSession
) -> None:
    headers = {"Authorization": new_company.headers["Authorization"]}
    assert (await guarded.get("/sensitive", headers=headers)).status_code == 200

    past = datetime.now(UTC) - timedelta(minutes=6)
    await session.execute(update(RefreshSession).values(password_confirmed_at=past))
    await session.commit()
    session.expire_all()
    # A refresh is not a password
    await new_company.post("/api/auth/refresh")
    response = await guarded.get("/sensitive", headers=headers)
    assert (response.status_code, response.json()["code"]) == (
        403,
        "password_confirmation_required",
    )

    url = "/api/auth/password/confirm"
    wrong = await new_company.post(url, json={"password": "wrong"})
    assert (wrong.status_code, wrong.json()["code"]) == (403, "wrong_password")
    assert (await new_company.post(url, json={"password": PASSWORD})).status_code == 200
    session.expire_all()
    assert (await guarded.get("/sensitive", headers=headers)).status_code == 200


async def test_password_reset_from_console(new_company: AsyncClient, session: AsyncSession) -> None:
    assert await reset_accountant_password(session, SecretStr("brand-new-password")) == LOGIN
    assert (await new_company.get("/api/auth/me")).status_code == 401
    assert (await sign_in(new_company)).status_code == 401
    assert (await sign_in(new_company, password="brand-new-password")).status_code == 200
    actions = (await session.scalars(select(JournalEntry.action))).all()
    assert "auth.password_reset" in actions


async def test_password_reset_without_accountant(session: AsyncSession) -> None:
    assert await reset_accountant_password(session, SecretStr("brand-new-password")) is None


async def test_tokens_are_stored_as_hashes(new_company: AsyncClient, session: AsyncSession) -> None:
    dump = str((await session.execute(text("SELECT * FROM refresh_session"))).all())
    dump += str((await session.execute(text('SELECT * FROM "user"'))).all())
    assert new_company.cookies[REFRESH_COOKIE].split(".")[1] not in dump
    assert PASSWORD not in dump
