# SPDX-License-Identifier: AGPL-3.0-or-later
from typing import Annotated

from fastapi import Depends, Request

from src.wallet.client import WalletClient


def get_wallet(request: Request) -> WalletClient:
    return request.state.wallet


WalletDep = Annotated[WalletClient, Depends(get_wallet)]
