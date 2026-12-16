# SPDX-License-Identifier: AGPL-3.0-or-later
# Opens the wallet client selected by WALLET_BACKEND.
import logging
from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager

import httpx

from src.config.settings import Settings, WalletBackend
from src.wallet.client import WalletClient
from src.wallet.http import HttpWalletClient
from src.wallet.mock import MockWalletClient

logger = logging.getLogger(__name__)


@asynccontextmanager
async def open_wallet_client(settings: Settings) -> AsyncGenerator[WalletClient]:
    if settings.wallet_backend is WalletBackend.MOCK:
        logger.warning("Mock wallet is used, no real transactions will be sent")
        yield MockWalletClient(
            initial_balance_zat=settings.wallet_mock_balance_zat,
            seconds_per_block=settings.wallet_mock_block_seconds,
            state_file=settings.wallet_mock_state_file,
        )
        return
    # The token is checked in Settings, so it is always present here
    token = settings.wallet_token.get_secret_value() if settings.wallet_token else ""
    async with httpx.AsyncClient(
        base_url=settings.wallet_url,
        headers={"Authorization": f"Bearer {token}"},
        # Building a proof takes seconds, connecting inside the docker network does not
        timeout=httpx.Timeout(settings.wallet_timeout_seconds, connect=5),
        trust_env=False,
    ) as http:
        yield HttpWalletClient(http)
