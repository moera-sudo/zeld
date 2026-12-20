# SPDX-License-Identifier: AGPL-3.0-or-later
import logging
from typing import Any, TypeVar

import httpx
from pydantic import BaseModel, SecretStr, TypeAdapter, ValidationError

from src.wallet.exceptions import (
    WALLET_ERRORS,
    WalletProtocolError,
    WalletTimeoutError,
    WalletUnavailableError,
)
from src.wallet.schemas import (
    AddressInfo,
    Balance,
    CreatedWallet,
    ImportedWallet,
    IncomingPayment,
    SendRequest,
    SendResult,
    WalletStatus,
)

logger = logging.getLogger(__name__)

T = TypeVar("T")


class _Address(BaseModel):
    address: str


class _Fee(BaseModel):
    fee_zat: int


class _Memo(BaseModel):
    memo: str | None


class HttpWalletClient:
    """Client of the zeld-wallet service. The wire contract is in OVERVIEW.md, "Wallet service".

    It never retries by itself: only the caller knows whether a repeat is safe.
    """

    def __init__(self, http: httpx.AsyncClient) -> None:
        self._http = http

    async def get_status(self) -> WalletStatus:
        return await self._call(WalletStatus, "GET", "/v1/status")

    async def create_wallet(self, password: SecretStr) -> CreatedWallet:
        body = {"password": password.get_secret_value()}
        return await self._call(CreatedWallet, "POST", "/v1/wallet", body)

    async def confirm_seed(self, words: dict[int, SecretStr]) -> None:
        body = {"words": {str(key): word.get_secret_value() for key, word in words.items()}}
        await self._request("POST", "/v1/wallet/confirm-seed", body)

    async def import_wallet(
        self, seed_phrase: SecretStr, password: SecretStr, birthday_height: int | None = None
    ) -> ImportedWallet:
        body = {
            "seed_phrase": seed_phrase.get_secret_value(),
            "password": password.get_secret_value(),
            "birthday_height": birthday_height,
        }
        return await self._call(ImportedWallet, "POST", "/v1/wallet/import", body)

    async def unlock(self, password: SecretStr) -> None:
        await self._request("POST", "/v1/wallet/unlock", {"password": password.get_secret_value()})

    async def lock(self) -> None:
        await self._request("POST", "/v1/wallet/lock")

    async def get_address(self, account_id: str) -> str:
        path = f"/v1/accounts/{account_id}/address"
        return (await self._call(_Address, "GET", path)).address

    async def get_balance(self, account_id: str) -> Balance:
        return await self._call(Balance, "GET", f"/v1/accounts/{account_id}/balance")

    async def validate_address(self, address: str) -> AddressInfo:
        # POST keeps the address out of URLs and access logs
        return await self._call(AddressInfo, "POST", "/v1/addresses/validate", {"address": address})

    async def estimate_fee(self, account_id: str, to: str, amount_zat: int) -> int:
        body = {"to": to, "amount_zat": amount_zat}
        path = f"/v1/accounts/{account_id}/fee"
        return (await self._call(_Fee, "POST", path, body)).fee_zat

    async def send(self, account_id: str, request: SendRequest) -> SendResult:
        path = f"/v1/accounts/{account_id}/sends"
        return await self._call(SendResult, "POST", path, request.model_dump())

    async def get_send_by_key(self, idempotency_key: str) -> SendResult | None:
        params = {"idempotency_key": idempotency_key}
        return await self._call(SendResult | None, "GET", "/v1/sends", params=params)

    async def list_incoming(self, account_id: str, since_height: int = 0) -> list[IncomingPayment]:
        path = f"/v1/accounts/{account_id}/incoming"
        params = {"since_height": since_height}
        return await self._call(list[IncomingPayment], "GET", path, params=params)

    async def get_sent_memo(self, txid: str) -> str | None:
        return (await self._call(_Memo, "GET", f"/v1/transactions/{txid}/memo")).memo

    async def _call(
        self,
        model: Any,
        method: str,
        path: str,
        body: dict[str, Any] | None = None,
        params: dict[str, Any] | None = None,
    ) -> Any:
        response = await self._request(method, path, body, params)
        try:
            return TypeAdapter(model).validate_json(response.content)
        except ValidationError:
            # **Important: the pydantic error contains the response, which may hold a seed phrase
            logger.error("Wallet answer does not match the contract", extra={"path": path})
            raise WalletProtocolError from None

    async def _request(
        self,
        method: str,
        path: str,
        body: dict[str, Any] | None = None,
        params: dict[str, Any] | None = None,
    ) -> httpx.Response:
        try:
            response = await self._http.request(method, path, json=body, params=params)
        except (httpx.ConnectError, httpx.ConnectTimeout, httpx.PoolTimeout) as exc:
            # The request was never delivered, so nothing has happened
            logger.warning("Wallet is unreachable", extra={"error": type(exc).__name__})
            raise WalletUnavailableError from exc
        except httpx.TransportError as exc:
            logger.warning("No answer from the wallet", extra={"error": type(exc).__name__})
            raise WalletTimeoutError from exc
        if response.is_success:
            return response
        raise self._error(response, path)

    @staticmethod
    def _error(response: httpx.Response, path: str) -> Exception:
        try:
            code = response.json()["code"]
            return WALLET_ERRORS[code]()
        except ValueError, KeyError, TypeError:
            logger.error(
                "Unexpected wallet error", extra={"path": path, "status": response.status_code}
            )
            return WalletProtocolError()
