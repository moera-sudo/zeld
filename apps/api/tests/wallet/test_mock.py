# SPDX-License-Identifier: AGPL-3.0-or-later
import time
from pathlib import Path

import pytest
from httpx import AsyncClient
from pydantic import SecretStr, ValidationError

from src.config.settings import Settings, WalletBackend
from src.wallet.factory import open_wallet_client
from src.wallet.http import HttpWalletClient
from src.wallet.mock import MockWalletClient
from src.wallet.mock_chain import random_address
from src.wallet.schemas import SendRequest
from tests.wallet.conftest import PASSWORD


async def test_state_survives_restart(tmp_path: Path) -> None:
    path = tmp_path / "wallet.json"
    first = MockWalletClient(initial_balance_zat=1_000_000, state_file=path)
    created = await first.create_wallet(PASSWORD)
    words = created.seed_phrase.get_secret_value().split()
    await first.confirm_seed({1: SecretStr(words[0])})
    request = SendRequest(to=random_address(), amount_zat=1_000, idempotency_key="salary:e1:p1")
    sent = await first.send(created.account_id, request)

    second = MockWalletClient(state_file=path)
    status = await second.get_status()
    # Like the real service, the wallet is locked after a restart
    assert status.initialized and status.locked
    assert (await second.send(created.account_id, request)).txid == sent.txid
    assert PASSWORD.get_secret_value() not in path.read_text()


async def test_blocks_appear_with_time(monkeypatch: pytest.MonkeyPatch) -> None:
    wallet = MockWalletClient(seconds_per_block=5)
    start = (await wallet.get_status()).chain_height
    now = time.time()
    monkeypatch.setattr(time, "time", lambda: now + 52)
    assert (await wallet.get_status()).chain_height == start + 10


async def test_development_endpoints(client: AsyncClient) -> None:
    deposit = {"amount_zat": 5}
    response = await client.post("/api/dev/wallet/deposit", json=deposit)
    assert response.status_code == 409
    assert response.json()["code"] == "wallet_not_initialized"

    first = (await client.post("/api/dev/wallet/mine", json={"blocks": 1})).json()["height"]
    second = (await client.post("/api/dev/wallet/mine", json={"blocks": 7})).json()["height"]
    assert second - first >= 7

    response = await client.post("/api/dev/wallet/faults", json={"fault": "unavailable"})
    assert response.status_code == 204


async def test_backend_selection(monkeypatch: pytest.MonkeyPatch) -> None:
    async with open_wallet_client(Settings()) as wallet:
        assert isinstance(wallet, MockWalletClient)

    monkeypatch.setenv("WALLET_BACKEND", "http")
    with pytest.raises(ValidationError, match="WALLET_TOKEN"):
        Settings()
    monkeypatch.setenv("WALLET_TOKEN", "token")
    settings = Settings()
    assert settings.wallet_backend is WalletBackend.HTTP
    async with open_wallet_client(settings) as wallet:
        assert isinstance(wallet, HttpWalletClient)


def test_mock_is_forbidden_in_production(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("ENVIRONMENT", "production")
    with pytest.raises(ValidationError, match="mock"):
        Settings()
