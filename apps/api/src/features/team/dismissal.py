# SPDX-License-Identifier: AGPL-3.0-or-later
# Dismissing an employee into the archive and restoring them. The history of payouts stays.
import logging
import uuid
from dataclasses import dataclass
from datetime import UTC, datetime

from sqlalchemy import delete, update
from sqlalchemy.ext.asyncio import AsyncSession

from src.features.auth.models import RefreshSession, User
from src.features.auth.service import CurrentAuth
from src.features.bonuses.constants import BonusStatus
from src.features.bonuses.models import Bonus
from src.features.invites.models import Invite
from src.features.payouts import service as payouts_service
from src.features.payouts.cancellation import cancel_payout
from src.features.payouts.constants import CancelReason
from src.features.payouts.exceptions import PayoutInFlightError, PayoutNotCancellableError
from src.features.team import service as team_service
from src.features.team.constants import EmployeeStatus
from src.features.team.exceptions import EmployeeDismissedError, EmployeeNotDismissedError
from src.features.team.models import Employee
from src.features.zns.models import ZnsBinding
from src.wallet.client import WalletClient
from src.wallet.exceptions import WalletError

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class Dismissal:
    employee: Employee
    cancelled_payouts: int
    payouts_in_flight: int


async def dismiss_employee(
    db: AsyncSession, wallet: WalletClient, auth: CurrentAuth, employee_id: uuid.UUID
) -> Dismissal:
    """Sign the employee out for good and cancel every payout that has not left. Commits."""
    employee = await team_service.get_employee(db, auth.company.id, employee_id, lock=True)
    if employee.status is EmployeeStatus.DISMISSED:
        raise EmployeeDismissedError
    employee.status = EmployeeStatus.DISMISSED
    await _close_access(db, employee)
    await db.execute(delete(Invite).where(Invite.employee_id == employee.id))
    # The name is not watched any more, a dismissed employee is not paid anyway
    await db.execute(delete(ZnsBinding).where(ZnsBinding.employee_id == employee.id))
    await db.execute(
        update(Bonus)
        .where(Bonus.employee_id == employee.id, Bonus.status == BonusStatus.DRAFT)
        .values(status=BonusStatus.CANCELLED)
    )
    team_service.add_employee_entry(db, employee, "employee.dismissed", auth.user.id)
    # **Important: the status is saved first, so the queue stops paying before the cancellation
    await db.commit()

    cancelled, in_flight = await _cancel_payouts(db, wallet, auth, employee.id)
    logger.info(
        "Employee %s dismissed: %d payouts cancelled, %d in flight",
        employee.id,
        cancelled,
        in_flight,
    )
    employee = await team_service.get_employee(db, auth.company.id, employee_id)
    return Dismissal(employee, cancelled, in_flight)


async def restore_employee(db: AsyncSession, auth: CurrentAuth, employee_id: uuid.UUID) -> Employee:
    """Back from the archive as paused: the accountant resumes payouts when ready. Commits."""
    employee = await team_service.get_employee(db, auth.company.id, employee_id, lock=True)
    if employee.status is not EmployeeStatus.DISMISSED:
        raise EmployeeNotDismissedError
    employee.status = EmployeeStatus.PAUSED if employee.user_id else EmployeeStatus.INVITED
    if employee.user_id:
        user = await db.get_one(User, employee.user_id)
        user.is_active = True
    team_service.add_employee_entry(db, employee, "employee.restored", auth.user.id)
    await db.commit()
    return employee


async def _close_access(db: AsyncSession, employee: Employee) -> None:
    if employee.user_id is None:
        return
    user = await db.get_one(User, employee.user_id)
    # Access tokens check it on every request, so the cabinet closes right away
    user.is_active = False
    await db.execute(
        update(RefreshSession)
        .where(RefreshSession.user_id == user.id, RefreshSession.revoked_at.is_(None))
        .values(revoked_at=datetime.now(UTC))
    )


async def _cancel_payouts(
    db: AsyncSession, wallet: WalletClient, auth: CurrentAuth, employee_id: uuid.UUID
) -> tuple[int, int]:
    cancelled = in_flight = 0
    for payout_id in await payouts_service.list_cancellable_ids(db, auth.company.id, employee_id):
        try:
            await cancel_payout(
                db,
                wallet,
                auth.company.id,
                payout_id,
                user_id=auth.user.id,
                reason=CancelReason.EMPLOYEE_DISMISSED,
            )
            cancelled += 1
        except PayoutNotCancellableError:
            # The queue took it meanwhile, it is counted below with the other sent ones
            continue
        except (PayoutInFlightError, WalletError) as exc:
            # Left as it is, the accountant sees it on the payouts page
            logger.warning("Payout %s of a dismissed employee stays: %s", payout_id, exc.code)
            in_flight += 1
    in_flight += await payouts_service.count_in_flight(db, auth.company.id, employee_id)
    return cancelled, in_flight
