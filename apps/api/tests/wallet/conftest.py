# SPDX-License-Identifier: AGPL-3.0-or-later
from collections.abc import AsyncIterator
from dataclasses import dataclass

import httpx
import pytest
from pydantic import SecretStr

from src.wallet.client import WalletClient
from src.wallet.http import HttpWalletClient
from src.wallet.mock import MockWalletClient
from tests.wallet.fake_server import TOKEN, create_fake_server

PASSWORD = SecretStr("wallet-password")


@dataclass
class Harness:
    """The client under test and the simulated chain behind it."""

    client: WalletClient
    chain: MockWalletClient
    account_id: str = ""

    async def set_up(self, *deposits: int) -> Harness:
        created = await self.client.create_wallet(PASSWORD)
        words = created.seed_phrase.get_secret_value().split()
        await self.client.confirm_seed({1: SecretStr(words[0]), 24: SecretStr(words[23])})
        self.account_id = created.account_id
        for amount in deposits:
            self.chain.deposit(amount)
        self.chain.mine(10)
        return self


@pytest.fixture(params=["mock", "http"])
async def wallet(request: pytest.FixtureRequest) -> AsyncIterator[Harness]:
    chain = MockWalletClient()
    if request.param == "mock":
        yield Harness(chain, chain)
        return
    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=create_fake_server(chain)),
        base_url="http://wallet",
        headers={"Authorization": f"Bearer {TOKEN}"},
    ) as http:
        yield Harness(HttpWalletClient(http), chain)
