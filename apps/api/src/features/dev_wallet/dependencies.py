# SPDX-License-Identifier: AGPL-3.0-or-later
from fastapi import Depends

from src.dependencies import get_wallet
from src.exceptions import NotFoundError
from src.wallet.client import WalletClient
from src.wallet.mock import MockWalletClient


def get_mock_wallet(wallet: WalletClient = Depends(get_wallet)) -> MockWalletClient:
    # The router is connected only with the mock, this check is the second line of defence
    if not isinstance(wallet, MockWalletClient):
        raise NotFoundError
    return wallet
