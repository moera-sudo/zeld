# SPDX-License-Identifier: AGPL-3.0-or-later
# Background payouts: continues approved periods, waiting bonuses and sent payouts on its own.
import asyncio
import logging
import time
import uuid
from dataclasses import dataclass

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from src.config.database import AsyncSessionLocal, engine
from src.features.bonuses import service as bonuses_service
from src.features.notifications import service as notifications_service
from src.features.notifications.constants import NotificationEvent
from src.features.notifications.service import Notifier, get_notifier
from src.features.payouts import service as payouts_service
from src.features.payroll import period_service
from src.features.scheduler.config import scheduler_settings
from src.features.team.models import Company
from src.features.zns import service as zns_service
from src.features.zns.resolver import ZnsResolver, get_zns_resolver
from src.wallet.client import WalletClient

logger = logging.getLogger(__name__)

# **Important: one scheduler per database, a second API process waits instead of paying in parallel
ADVISORY_LOCK_KEY = 0x7A656C64


@dataclass
class SchedulerState:
    # Monotonic time of the last ZNS check, None before the first one
    zns_checked_at: float | None = None


async def run_company_cycle(
    db: AsyncSession, wallet: WalletClient, notifier: Notifier, company_id: uuid.UUID
) -> None:
    """One pass over the money of a company. Every step commits, an error stops only the rest."""
    # Sent payouts first: their state decides what the queue may send now
    await payouts_service.reconcile(db, wallet, company_id)
    company = await db.get_one(Company, company_id)
    for period_id in await period_service.list_due_period_ids(db, company):
        before = (await period_service.get_period(db, company_id, period_id)).status
        period, payouts = await period_service.process_period(db, wallet, company_id, period_id)
        await period_service.notify_progress(notifier, before, period, payouts)
    for payout_id in await bonuses_service.list_waiting_bonus_payouts(db, company_id):
        await bonuses_service.send_waiting_bonus(db, wallet, company_id, payout_id)
    # Ends the last read, no transaction stays open until the next cycle
    await db.commit()


async def refresh_company_names(
    db: AsyncSession, resolver: ZnsResolver, notifier: Notifier, company_id: uuid.UUID
) -> None:
    result = await zns_service.refresh_company(db, resolver, company_id)
    if result.changed:
        await notifications_service.notify(
            notifier, NotificationEvent.ZNS_ADDRESS_CHANGED, count=result.changed
        )


async def run_cycle(wallet: WalletClient, state: SchedulerState) -> None:
    # The lock lives on its own connection: a session gives its connection back on every commit
    async with engine.connect() as lock_connection:
        locked = await lock_connection.scalar(select(func.pg_try_advisory_lock(ADVISORY_LOCK_KEY)))
        if not locked:
            logger.debug("Another scheduler is running, this one skips the cycle")
            return
        try:
            async with AsyncSessionLocal() as db:
                await _run_locked_cycle(db, wallet, state)
        finally:
            await lock_connection.scalar(select(func.pg_advisory_unlock(ADVISORY_LOCK_KEY)))


async def _run_locked_cycle(db: AsyncSession, wallet: WalletClient, state: SchedulerState) -> None:
    notifier = get_notifier()
    company_ids = list(
        await db.scalars(select(Company.id).where(Company.wallet_account_id.is_not(None)))
    )
    await db.commit()
    zns_due = (
        state.zns_checked_at is None
        or time.monotonic() - state.zns_checked_at
        >= scheduler_settings.scheduler_zns_refresh_seconds
    )
    for company_id in company_ids:
        try:
            await run_company_cycle(db, wallet, notifier, company_id)
            if zns_due:
                await refresh_company_names(db, get_zns_resolver(), notifier, company_id)
        except Exception:
            # The next cycle starts again from the database, nothing is half done in memory
            await db.rollback()
            logger.exception("Scheduler cycle of company %s failed", company_id)
    if zns_due:
        state.zns_checked_at = time.monotonic()


async def run_forever(wallet: WalletClient) -> None:
    """Started by the API lifespan and cancelled when it stops."""
    logger.info("Scheduler started, every %s s", scheduler_settings.scheduler_interval_seconds)
    state = SchedulerState()
    while True:
        try:
            await run_cycle(wallet, state)
        except Exception:
            logger.exception("Scheduler cycle failed")
        await asyncio.sleep(scheduler_settings.scheduler_interval_seconds)
