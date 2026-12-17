# SPDX-License-Identifier: AGPL-3.0-or-later
# Manual control of the mock wallet, not available with the real one.
from fastapi import APIRouter, Depends, status

from src.exceptions import NotFoundError, error_responses
from src.features.dev_wallet.dependencies import get_mock_wallet
from src.features.dev_wallet.schemas import (
    DepositRequest,
    DepositResponse,
    FaultRequest,
    MineRequest,
    MineResponse,
    SentPaymentResponse,
)
from src.wallet.exceptions import WalletNotInitializedError
from src.wallet.mock import MockWalletClient

router = APIRouter(prefix="/dev/wallet", tags=["Development: mock wallet"])


@router.post(
    "/deposit",
    response_model=DepositResponse,
    summary="Simulate a top-up",
    description="Adds an incoming payment. It becomes spendable after 10 simulated blocks.",
    responses=error_responses(NotFoundError, WalletNotInitializedError),
)
async def deposit(
    payload: DepositRequest, wallet: MockWalletClient = Depends(get_mock_wallet)
) -> DepositResponse:
    return DepositResponse(txid=wallet.deposit(payload.amount_zat, payload.memo))


@router.post(
    "/mine",
    response_model=MineResponse,
    summary="Add blocks to the simulated chain",
    description="Confirms transactions immediately instead of waiting for automatic blocks.",
    responses=error_responses(NotFoundError),
)
async def mine(
    payload: MineRequest, wallet: MockWalletClient = Depends(get_mock_wallet)
) -> MineResponse:
    return MineResponse(height=wallet.mine(payload.blocks))


@router.post(
    "/faults",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Make a wallet call fail once",
    description=(
        "`unavailable` affects the next call of any kind, both timeouts affect the next send. "
        "After `timeout_after_send` the money has left although the caller sees an error."
    ),
    responses=error_responses(NotFoundError),
)
async def add_fault(
    payload: FaultRequest, wallet: MockWalletClient = Depends(get_mock_wallet)
) -> None:
    wallet.fail_next(payload.fault)


@router.get(
    "/sent",
    response_model=list[SentPaymentResponse],
    summary="List sent payments",
    description=(
        "Newest first. Replaces the wallet of the recipient: the code of an address check is in "
        "the memo of the first item."
    ),
    responses=error_responses(NotFoundError),
)
async def list_sent_payments(
    wallet: MockWalletClient = Depends(get_mock_wallet),
) -> list[SentPaymentResponse]:
    return [
        SentPaymentResponse(
            to=send.to, amount_zat=send.amount_zat, memo=send.memo, idempotency_key=key
        )
        for key, send in reversed(wallet.chain.state.sends.items())
    ]
