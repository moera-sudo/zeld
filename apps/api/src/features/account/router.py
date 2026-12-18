# SPDX-License-Identifier: AGPL-3.0-or-later
# Company account: balance, top-up address and wallet lock.
from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession

from src.config.database import get_db
from src.dependencies import get_wallet, require_accountant
from src.exceptions import UnauthorizedError, error_responses, private_validation
from src.features.account import service as account_service
from src.features.account.dependencies import get_account_id
from src.features.account.exceptions import AccountNotReadyError
from src.features.account.schemas import (
    AccountHealthResponse,
    AccountResponse,
    AddressResponse,
    PaymentLinkRequest,
    PaymentLinkResponse,
    UnlockRequest,
)
from src.features.account.utils import build_payment_uri
from src.features.auth.exceptions import AccountantOnlyError
from src.features.auth.service import CurrentAuth
from src.features.journal import service as journal_service
from src.wallet.client import WalletClient
from src.wallet.exceptions import WalletUnavailableError, WrongWalletPasswordError

router = APIRouter(prefix="/account", tags=["Company account"])

# Every endpoint of this router can return them
common_errors = (
    UnauthorizedError,
    AccountantOnlyError,
    AccountNotReadyError,
    WalletUnavailableError,
)


@router.get(
    "",
    response_model=AccountResponse,
    summary="Get the balance and the wallet state",
    description="Accountant only. Change needs 3 confirmations, incoming payments need 10.",
    responses=error_responses(*common_errors),
)
async def get_account(
    account_id: str = Depends(get_account_id), wallet: WalletClient = Depends(get_wallet)
) -> AccountResponse:
    wallet_status = await wallet.get_status()
    balance = await wallet.get_balance(account_id)
    return AccountResponse(
        spendable_zat=balance.spendable_zat,
        pending_zat=balance.pending_zat,
        locked=wallet_status.locked,
        connected=wallet_status.connected,
        synced=wallet_status.synced,
        chain_height=wallet_status.chain_height,
        scanned_height=wallet_status.scanned_height,
    )


@router.get(
    "/health",
    response_model=AccountHealthResponse,
    summary="Explain whether payouts can go now",
    description=(
        "Accountant only. Never fails because of the wallet: when the wallet service, the "
        "Zcash network or the money is the problem, it is listed in `problems` with a plain "
        "message and who has to act. `shortfall_zat` tells how much to top up for all waiting "
        "payouts. Poll it to show a banner."
    ),
    responses=error_responses(UnauthorizedError, AccountantOnlyError),
)
async def get_account_health(
    auth: CurrentAuth = Depends(require_accountant),
    wallet: WalletClient = Depends(get_wallet),
    db: AsyncSession = Depends(get_db),
) -> AccountHealthResponse:
    return await account_service.get_health(db, wallet, auth.company)


@router.get(
    "/address",
    response_model=AddressResponse,
    summary="Get the top-up address",
    description="Accountant only.",
    responses=error_responses(*common_errors),
)
async def get_address(
    account_id: str = Depends(get_account_id), wallet: WalletClient = Depends(get_wallet)
) -> AddressResponse:
    address = await wallet.get_address(account_id)
    return AddressResponse(address=address, payment_uri=build_payment_uri(address))


@router.post(
    "/payment-link",
    response_model=PaymentLinkResponse,
    summary="Build a top-up link with an amount",
    description="Accountant only. POST keeps the amount out of URLs and access logs.",
    responses=error_responses(*common_errors),
)
async def create_payment_link(
    payload: PaymentLinkRequest,
    account_id: str = Depends(get_account_id),
    wallet: WalletClient = Depends(get_wallet),
) -> PaymentLinkResponse:
    address = await wallet.get_address(account_id)
    payment_uri = build_payment_uri(address, payload.amount_zat, payload.memo)
    return PaymentLinkResponse(payment_uri=payment_uri)


@router.post(
    "/unlock",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Unlock the wallet",
    description="Needed after every restart of the wallet service. The password is not stored.",
    responses=error_responses(*common_errors, WrongWalletPasswordError),
    dependencies=[Depends(get_account_id)],
)
@private_validation(WrongWalletPasswordError)
async def unlock_wallet(
    payload: UnlockRequest,
    auth: CurrentAuth = Depends(require_accountant),
    wallet: WalletClient = Depends(get_wallet),
    db: AsyncSession = Depends(get_db),
) -> None:
    await wallet.unlock(payload.password)
    journal_service.add_entry(db, auth.company.id, "wallet.unlocked", user_id=auth.user.id)
    await db.commit()


@router.post(
    "/lock",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Lock the wallet",
    description="Stops all payouts immediately until the next unlock.",
    responses=error_responses(*common_errors),
    dependencies=[Depends(get_account_id)],
)
async def lock_wallet(
    auth: CurrentAuth = Depends(require_accountant),
    wallet: WalletClient = Depends(get_wallet),
    db: AsyncSession = Depends(get_db),
) -> None:
    await wallet.lock()
    journal_service.add_entry(db, auth.company.id, "wallet.locked", user_id=auth.user.id)
    await db.commit()
