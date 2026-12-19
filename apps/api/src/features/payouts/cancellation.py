# SPDX-License-Identifier: AGPL-3.0-or-later
# Cancelling a payout together with what depends on it: its pay period and its bonus.
import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from src.features.bonuses.constants import BonusStatus
from src.features.bonuses.models import Bonus
from src.features.payouts import service as payouts_service
from src.features.payouts.constants import CancelReason, PayoutKind
from src.features.payouts.models import Payout
from src.features.payroll import period_service
from src.wallet.client import WalletClient


async def cancel_payout(
    db: AsyncSession,
    wallet: WalletClient,
    company_id: uuid.UUID,
    payout_id: uuid.UUID,
    *,
    user_id: uuid.UUID | None,
    reason: CancelReason = CancelReason.BY_ACCOUNTANT,
) -> Payout:
    """Cancel a payout that has not left. Commits."""
    payout = await payouts_service.cancel(
        db, wallet, company_id, payout_id, user_id=user_id, reason=reason
    )
    if payout.kind is PayoutKind.BONUS:
        await _cancel_bonus_of(db, payout)
    elif payout.period_id:
        # The period may be complete now: every other payout may be final already
        await period_service.refresh_period_status(db, company_id, payout.period_id)
    return await payouts_service.get_payout(db, company_id, payout_id)


async def _cancel_bonus_of(db: AsyncSession, payout: Payout) -> None:
    bonus = await db.scalar(select(Bonus).where(Bonus.payout_id == payout.id).with_for_update())
    if bonus is not None and bonus.status is not BonusStatus.CANCELLED:
        bonus.status = BonusStatus.CANCELLED
        await db.commit()
