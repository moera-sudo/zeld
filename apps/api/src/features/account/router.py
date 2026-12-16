# SPDX-License-Identifier: AGPL-3.0-or-later
import asyncio
from http import HTTPStatus

from fastapi import APIRouter

from src.core.db import SessionDep
from src.core.exceptions import UnauthorizedError, error_responses
from src.features.account.dependencies import AccountIdDep
from src.features.account.exceptions import AccountNotReadyError
from src.features.account.schemas import (
    AccountResponse,
    AddressResponse,
    PaymentLinkRequest,
    PaymentLinkResponse,
    UnlockRequest,
)
from src.features.account.utils import build_payment_uri
from src.features.auth.dependencies import AccountantDep
from src.features.auth.exceptions import AccountantOnlyError
from src.features.journal import service as journal
from src.wallet.dependencies import WalletDep
from src.wallet.exceptions import WalletUnavailableError, WrongWalletPasswordError

router = APIRouter(prefix="/account", tags=["Company account"])

_ERRORS = (UnauthorizedError, AccountantOnlyError, AccountNotReadyError, WalletUnavailableError)


@router.get(
    "",
    response_model=AccountResponse,
    summary="Get the balance and the wallet state",
    description="Accountant only. Change needs 3 confirmations, incoming payments need 10.",
    responses=error_responses(*_ERRORS),
)
async def get_account(account_id: AccountIdDep, wallet: WalletDep) -> AccountResponse:
    status, balance = await asyncio.gather(wallet.get_status(), wallet.get_balance(account_id))
    return AccountResponse(
        spendable_zat=balance.spendable_zat,
        pending_zat=balance.pending_zat,
        locked=status.locked,
        connected=status.connected,
        synced=status.synced,
        chain_height=status.chain_height,
        scanned_height=status.scanned_height,
    )


@router.get(
    "/address",
    response_model=AddressResponse,
    summary="Get the top-up address",
    description="Accountant only.",
    responses=error_responses(*_ERRORS),
)
async def get_address(account_id: AccountIdDep, wallet: WalletDep) -> AddressResponse:
    address = await wallet.get_address(account_id)
    return AddressResponse(address=address, payment_uri=build_payment_uri(address))


@router.post(
    "/payment-link",
    response_model=PaymentLinkResponse,
    summary="Build a top-up link with an amount",
    description="Accountant only. POST keeps the amount out of URLs and access logs.",
    responses=error_responses(*_ERRORS),
)
async def create_payment_link(
    body: PaymentLinkRequest, account_id: AccountIdDep, wallet: WalletDep
) -> PaymentLinkResponse:
    address = await wallet.get_address(account_id)
    return PaymentLinkResponse(payment_uri=build_payment_uri(address, body.amount_zat, body.memo))


@router.post(
    "/unlock",
    status_code=HTTPStatus.NO_CONTENT,
    summary="Unlock the wallet",
    description="Needed after every restart of the wallet service. The password is not stored.",
    responses=error_responses(*_ERRORS, WrongWalletPasswordError),
)
async def unlock(
    body: UnlockRequest,
    auth: AccountantDep,
    account_id: AccountIdDep,
    wallet: WalletDep,
    session: SessionDep,
) -> None:
    await wallet.unlock(body.password)
    journal.record(
        session,
        company_id=auth.company.id,
        actor_user_id=auth.user.id,
        action="wallet.unlocked",
        entity="company",
        entity_id=auth.company.id,
    )
    await session.commit()


@router.post(
    "/lock",
    status_code=HTTPStatus.NO_CONTENT,
    summary="Lock the wallet",
    description="Stops all payouts immediately until the next unlock.",
    responses=error_responses(*_ERRORS),
)
async def lock(
    auth: AccountantDep, account_id: AccountIdDep, wallet: WalletDep, session: SessionDep
) -> None:
    await wallet.lock()
    journal.record(
        session,
        company_id=auth.company.id,
        actor_user_id=auth.user.id,
        action="wallet.locked",
        entity="company",
        entity_id=auth.company.id,
    )
    await session.commit()
