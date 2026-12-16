# SPDX-License-Identifier: AGPL-3.0-or-later
"""Reference implementation of the zeld-wallet HTTP contract on top of the mock."""

from typing import Any

from fastapi import Depends, FastAPI, Header
from pydantic import BaseModel, SecretStr

from src.core.exceptions import UnauthorizedError, register_exception_handlers
from src.wallet.mock import MockWalletClient
from src.wallet.schemas import SendRequest

TOKEN = "test-token"


class _Password(BaseModel):
    password: SecretStr


class _Words(BaseModel):
    words: dict[int, SecretStr]


class _Import(_Password):
    seed_phrase: SecretStr
    birthday_height: int | None


class _AddressBody(BaseModel):
    address: str


class _FeeBody(BaseModel):
    to: str
    amount_zat: int


async def _check_token(authorization: str = Header(default="")) -> None:
    if authorization != f"Bearer {TOKEN}":
        raise UnauthorizedError


def create_fake_server(mock: MockWalletClient) -> FastAPI:
    app = FastAPI(dependencies=[Depends(_check_token)])
    register_exception_handlers(app)

    @app.get("/v1/status")
    async def status() -> Any:
        return await mock.get_status()

    @app.post("/v1/wallet")
    async def create(body: _Password) -> Any:
        wallet = await mock.create_wallet(body.password)
        return wallet.model_dump() | {"seed_phrase": wallet.seed_phrase.get_secret_value()}

    @app.post("/v1/wallet/confirm-seed", status_code=204)
    async def confirm(body: _Words) -> None:
        await mock.confirm_seed(body.words)

    @app.post("/v1/wallet/import")
    async def import_(body: _Import) -> Any:
        return await mock.import_wallet(body.seed_phrase, body.password, body.birthday_height)

    @app.post("/v1/wallet/unlock", status_code=204)
    async def unlock(body: _Password) -> None:
        await mock.unlock(body.password)

    @app.post("/v1/wallet/lock", status_code=204)
    async def lock() -> None:
        await mock.lock()

    @app.get("/v1/accounts/{account_id}/address")
    async def address(account_id: str) -> Any:
        return {"address": await mock.get_address(account_id)}

    @app.get("/v1/accounts/{account_id}/balance")
    async def balance(account_id: str) -> Any:
        return await mock.get_balance(account_id)

    @app.get("/v1/accounts/{account_id}/incoming")
    async def incoming(account_id: str, since_height: int = 0) -> Any:
        return await mock.list_incoming(account_id, since_height)

    @app.post("/v1/accounts/{account_id}/fee")
    async def fee(account_id: str, body: _FeeBody) -> Any:
        return {"fee_zat": await mock.estimate_fee(account_id, body.to, body.amount_zat)}

    @app.post("/v1/accounts/{account_id}/sends")
    async def send(account_id: str, body: SendRequest) -> Any:
        return await mock.send(account_id, body)

    @app.get("/v1/sends")
    async def send_by_key(idempotency_key: str) -> Any:
        return await mock.get_send_by_key(idempotency_key)

    @app.post("/v1/addresses/validate")
    async def validate(body: _AddressBody) -> Any:
        return await mock.validate_address(body.address)

    @app.get("/v1/transactions/{txid}/memo")
    async def memo(txid: str) -> Any:
        return {"memo": await mock.get_sent_memo(txid)}

    return app
