# SPDX-License-Identifier: AGPL-3.0-or-later
from typing import Annotated

from fastapi import Depends

from src.features.account.exceptions import AccountNotReadyError
from src.features.auth.dependencies import AccountantDep


async def get_account_id(auth: AccountantDep) -> str:
    """Wallet account of the current company. Available to the accountant only."""
    if auth.company.wallet_account_id is None:
        raise AccountNotReadyError
    return auth.company.wallet_account_id


AccountIdDep = Annotated[str, Depends(get_account_id)]
