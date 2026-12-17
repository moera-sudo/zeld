# SPDX-License-Identifier: AGPL-3.0-or-later
"""Checks of the running zeld-wallet on testnet, started only by make test-testnet.

The wallet must be unlocked and have about 0.01 TAZ. It pays itself, so only fees are spent.
"""

import asyncio
import os
import time
from collections.abc import AsyncIterator

import httpx
import pytest

from src.wallet.constants import SendState
from src.wallet.exceptions import (
    AccountNotFoundError,
    IdempotencyConflictError,
    InsufficientFundsError,
    InvalidRecipientError,
)
from src.wallet.http import HttpWalletClient
from src.wallet.schemas import SendRequest, SendResult

ACCOUNT_ID = os.environ.get("TESTNET_ACCOUNT_ID", "")
AMOUNT_ZAT = 1_000
TIMEOUT_SECONDS = 600


@pytest.fixture
async def wallet() -> AsyncIterator[HttpWalletClient]:
    async with httpx.AsyncClient(
        base_url=os.environ["WALLET_URL"],
        timeout=120,
        headers={"Authorization": f"Bearer {os.environ['WALLET_TOKEN']}"},
    ) as http:
        yield HttpWalletClient(http)


async def wait_until_mined(wallet: HttpWalletClient, key: str) -> SendResult:
    deadline = time.monotonic() + TIMEOUT_SECONDS
    while time.monotonic() < deadline:
        result = await wallet.get_send_by_key(key)
        if result and result.state is SendState.MINED:
            return result
        await asyncio.sleep(5)
    raise TimeoutError("The transaction has not been mined in time")


async def test_payment_with_memo_is_sent_once(wallet: HttpWalletClient) -> None:
    status = await wallet.get_status()
    assert status.synced and not status.locked
    key = f"testnet:{int(time.time())}"
    request = SendRequest(
        to=await wallet.get_address(ACCOUNT_ID),
        amount_zat=AMOUNT_ZAT,
        memo="проверка zeld",
        idempotency_key=key,
    )
    results = await asyncio.gather(*(wallet.send(ACCOUNT_ID, request) for _ in range(5)))
    assert len({result.txid for result in results}) == 1

    with pytest.raises(IdempotencyConflictError):
        await wallet.send(ACCOUNT_ID, request.model_copy(update={"amount_zat": 1}))

    mined = await wait_until_mined(wallet, key)
    assert mined.txid == results[0].txid and mined.attempt == 1 and mined.confirmations >= 1
    assert await wallet.get_sent_memo(str(mined.txid)) == "проверка zeld"


async def test_refused_payment_leaves_no_record(wallet: HttpWalletClient) -> None:
    key = f"testnet:refused:{int(time.time())}"
    address = await wallet.get_address(ACCOUNT_ID)
    too_much = SendRequest(to=address, amount_zat=10**14, idempotency_key=key)
    with pytest.raises(InsufficientFundsError):
        await wallet.send(ACCOUNT_ID, too_much)
    with pytest.raises(InvalidRecipientError):
        await wallet.send(ACCOUNT_ID, too_much.model_copy(update={"to": "garbage"}))
    with pytest.raises(AccountNotFoundError):
        await wallet.send("other", too_much)
    assert await wallet.get_send_by_key(key) is None


async def test_fee_comes_from_the_library(wallet: HttpWalletClient) -> None:
    address = await wallet.get_address(ACCOUNT_ID)
    assert await wallet.estimate_fee(ACCOUNT_ID, address, AMOUNT_ZAT) >= 2_000
    assert await wallet.estimate_fee(ACCOUNT_ID, address, 10**14) >= 2_000
