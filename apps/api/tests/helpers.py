# SPDX-License-Identifier: AGPL-3.0-or-later
from typing import Any

from httpx import AsyncClient, Response
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from src.features.setup.service import issue_setup_code

LOGIN = "accountant@example.com"
PASSWORD = "login-password-1"
WALLET_PASSWORD = "wallet-password-1"
SETTINGS = {"public_url": "http://zeld.test", "payout_day": 5}


async def new_setup_code(session_factory: async_sessionmaker[AsyncSession]) -> str:
    async with session_factory() as session:
        code = await issue_setup_code(session)
    assert code
    return code


def company_body(code: str, **changes: Any) -> dict[str, Any]:
    return {
        "setup_code": code,
        "company_name": "Acme",
        "currency": "USD",
        "timezone": "Asia/Almaty",
        "login": LOGIN,
        "password": PASSWORD,
    } | changes


def use_token(client: AsyncClient, response: Response) -> None:
    client.headers["Authorization"] = f"Bearer {response.json()['access_token']}"


async def sign_in(client: AsyncClient, login: str = LOGIN, password: str = PASSWORD) -> Response:
    response = await client.post("/api/auth/login", json={"login": login, "password": password})
    if response.is_success:
        use_token(client, response)
    return response


async def create_company(client: AsyncClient, code: str) -> None:
    response = await client.post("/api/setup/company", json=company_body(code))
    assert response.status_code == 201, response.text
    use_token(client, response)


async def finish_setup(client: AsyncClient) -> None:
    created = await client.post("/api/setup/wallet", json={"password": WALLET_PASSWORD})
    seed = created.json()["seed_phrase"]
    words = {str(position): seed[position - 1] for position in (1, 12, 24)}
    confirmed = await client.post("/api/setup/wallet/confirm", json={"words": words})
    assert confirmed.status_code == 204, confirmed.text
    completed = await client.post("/api/setup/complete", json=SETTINGS)
    assert completed.status_code == 200, completed.text
