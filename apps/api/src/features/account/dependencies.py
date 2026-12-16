# SPDX-License-Identifier: AGPL-3.0-or-later
from fastapi import Depends

from src.dependencies import require_accountant
from src.features.account.exceptions import AccountNotReadyError
from src.features.auth.service import CurrentAuth


async def get_account_id(auth: CurrentAuth = Depends(require_accountant)) -> str:
    """Wallet account of the current company, for the accountant only."""
    if auth.company.wallet_account_id is None:
        raise AccountNotReadyError
    return auth.company.wallet_account_id
