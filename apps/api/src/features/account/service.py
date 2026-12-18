# SPDX-License-Identifier: AGPL-3.0-or-later
# State of the company account in plain words: wallet, network, lock and enough money.
import logging

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from src.features.account.schemas import AccountHealthResponse
from src.features.payouts.constants import PayoutStatus
from src.features.payouts.models import Payout
from src.features.payouts.problems import describe
from src.features.team.models import Company
from src.problems import Problem
from src.wallet.client import WalletClient
from src.wallet.exceptions import WalletError
from src.wallet.schemas import Balance, WalletStatus

logger = logging.getLogger(__name__)


async def get_health(
    db: AsyncSession, wallet: WalletClient, company: Company
) -> AccountHealthResponse:
    waiting_count, waiting_zat = await _waiting_payouts(db, company)
    problems: list[Problem] = []
    status: WalletStatus | None = None
    balance: Balance | None = None
    try:
        status = await wallet.get_status()
        if company.wallet_account_id and status.initialized:
            balance = await wallet.get_balance(company.wallet_account_id)
    except WalletError as exc:
        logger.warning("Account health without the wallet: %s", exc.code)
        _add(problems, exc.code)

    if status is not None:
        if not status.initialized or not company.wallet_account_id:
            _add(problems, "wallet_not_initialized")
        if not status.connected:
            _add(problems, "network_unreachable")
        if status.locked:
            _add(problems, "wallet_locked")
        if not status.synced:
            _add(problems, "wallet_syncing")

    shortfall = 0
    if balance is not None and waiting_zat > balance.spendable_zat:
        shortfall = max(0, waiting_zat - balance.spendable_zat - balance.pending_zat)
        _add(problems, "insufficient_funds" if shortfall else "funds_pending")

    return AccountHealthResponse(
        ok=not problems,
        wallet_reachable=status is not None,
        connected=status.connected if status else None,
        locked=status.locked if status else None,
        synced=status.synced if status else None,
        spendable_zat=balance.spendable_zat if balance else None,
        pending_zat=balance.pending_zat if balance else None,
        waiting_payouts=waiting_count,
        waiting_payouts_zat=waiting_zat,
        shortfall_zat=shortfall,
        problems=problems,
    )


async def _waiting_payouts(db: AsyncSession, company: Company) -> tuple[int, int]:
    """Count and sum of pending payouts. Amounts are encrypted, so they are summed here."""
    payouts = await db.scalars(
        select(Payout).where(Payout.company_id == company.id, Payout.status == PayoutStatus.PENDING)
    )
    amounts = [payout.amount_zat + (payout.network_fee_zat or 0) for payout in payouts]
    return len(amounts), sum(amounts)


def _add(problems: list[Problem], code: str) -> None:
    problem = describe(code)
    if problem is not None:
        problems.append(problem)
