# SPDX-License-Identifier: AGPL-3.0-or-later
# ZNS names of employees: linking, periodic checks and the payout pause after an address change.
import logging
import uuid
from dataclasses import dataclass
from datetime import UTC, datetime

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from src.features.auth.service import CurrentAuth
from src.features.team import address_service
from src.features.team import service as team_service
from src.features.team.models import Employee
from src.features.zns.constants import ZnsBindingStatus
from src.features.zns.exceptions import (
    ZnsBindingNotFoundError,
    ZnsNameNotFoundError,
    ZnsUnavailableError,
)
from src.features.zns.models import ZnsBinding
from src.features.zns.resolver import ZnsResolver, normalize_name
from src.wallet.client import WalletClient

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class LinkResult:
    binding: ZnsBinding
    # False when the address of the name is already the verified payout address
    test_transfer_sent: bool


@dataclass(frozen=True)
class RefreshResult:
    checked: int
    changed: int
    failed: int


async def get_binding(
    db: AsyncSession, employee_id: uuid.UUID, *, lock: bool = False
) -> ZnsBinding | None:
    query = (
        select(ZnsBinding)
        .where(ZnsBinding.employee_id == employee_id)
        .execution_options(populate_existing=True)
    )
    return await db.scalar(query.with_for_update() if lock else query)


async def get_synced_binding(db: AsyncSession, employee: Employee) -> ZnsBinding:
    """The binding with its status brought up to date. Does not commit."""
    binding = await get_binding(db, employee.id)
    if binding is None:
        raise ZnsBindingNotFoundError
    await _sync_status(db, employee, binding)
    return binding


async def link(
    db: AsyncSession,
    wallet: WalletClient,
    resolver: ZnsResolver,
    auth: CurrentAuth,
    employee_id: uuid.UUID,
    name: str | None = None,
) -> LinkResult:
    """Link a name, or check again the linked one when `name` is None. Commits.

    A new address is never trusted at once: it gets the usual test transfer with a code.
    """
    employee = await team_service.get_employee(db, auth.company.id, employee_id)
    binding = await get_binding(db, employee.id, lock=True)
    if name is None:
        if binding is None:
            raise ZnsBindingNotFoundError
        name = binding.name
    name = normalize_name(name)
    address = await resolver.resolve(name)
    if address is None:
        raise ZnsNameNotFoundError

    now = datetime.now(UTC)
    if binding is None:
        binding = ZnsBinding(employee_id=employee.id, name=name, checked_at=now)
        db.add(binding)
    binding.name = name
    binding.address = address
    binding.checked_at = now
    team_service.add_employee_entry(db, employee, "zns.linked", auth.user.id)

    verified = await team_service.get_verified_address(db, employee.id)
    if verified is not None and verified.address == address:
        binding.status = ZnsBindingStatus.ACTIVE
        await db.commit()
        logger.info("ZNS name of employee %s points to the verified address", employee.id)
        return LinkResult(binding, test_transfer_sent=False)

    # A changed binding stays paused until the new address is confirmed
    if binding.status is not ZnsBindingStatus.CHANGED:
        binding.status = ZnsBindingStatus.PENDING
    await address_service.request_check(db, wallet, auth, employee.id, address)
    logger.info("ZNS name of employee %s needs an address check", employee.id)
    return LinkResult(binding, test_transfer_sent=True)


async def unlink(db: AsyncSession, auth: CurrentAuth, employee_id: uuid.UUID) -> None:
    """Remove the name. The verified payout address stays as it is. Commits."""
    employee = await team_service.get_employee(db, auth.company.id, employee_id)
    binding = await get_binding(db, employee.id, lock=True)
    if binding is None:
        raise ZnsBindingNotFoundError
    await db.delete(binding)
    team_service.add_employee_entry(db, employee, "zns.unlinked", auth.user.id)
    await db.commit()


async def is_payout_paused(db: AsyncSession, employee_id: uuid.UUID) -> bool:
    """True while the ZNS name points to an address the employee has not confirmed."""
    binding = await get_binding(db, employee_id)
    if binding is None or binding.status is not ZnsBindingStatus.CHANGED:
        return False
    employee = await db.get_one(Employee, employee_id)
    await _sync_status(db, employee, binding)
    return binding.status is ZnsBindingStatus.CHANGED


async def list_bindings(db: AsyncSession, company_id: uuid.UUID) -> list[ZnsBinding]:
    result = await db.scalars(
        select(ZnsBinding)
        .join(Employee, Employee.id == ZnsBinding.employee_id)
        .where(Employee.company_id == company_id)
        .order_by(ZnsBinding.created_at)
    )
    return list(result)


async def refresh_company(
    db: AsyncSession, resolver: ZnsResolver, company_id: uuid.UUID
) -> RefreshResult:
    """Resolve every linked name again and pause payouts of changed ones. Commits.

    Call it regularly, e.g. before a payroll period is processed.
    """
    checked = changed = failed = 0
    for binding in await list_bindings(db, company_id):
        try:
            address = await resolver.resolve(binding.name)
        except ZnsUnavailableError:
            # Nothing is changed on an error: a lost answer is not a new address
            failed += 1
            continue
        checked += 1
        binding = await get_binding(db, binding.employee_id, lock=True)
        if binding is None:
            continue
        binding.checked_at = datetime.now(UTC)
        if address != binding.address:
            employee = await db.get_one(Employee, binding.employee_id)
            _mark_changed(db, employee, binding, address)
            changed += 1
        await db.commit()
    if changed:
        logger.warning("ZNS addresses changed for %s employees, their payouts are paused", changed)
    return RefreshResult(checked=checked, changed=changed, failed=failed)


def _mark_changed(
    db: AsyncSession, employee: Employee, binding: ZnsBinding, address: str | None
) -> None:
    binding.address = address
    binding.status = ZnsBindingStatus.CHANGED
    binding.changed_at = datetime.now(UTC)
    details = {"resolves": address is not None}
    team_service.add_employee_entry(db, employee, "zns.address_changed", details=details)
    logger.warning("ZNS name of employee %s points to a new address", employee.id)


async def _sync_status(db: AsyncSession, employee: Employee, binding: ZnsBinding) -> None:
    """A pending or changed name becomes active once its address is the verified one."""
    if binding.status is ZnsBindingStatus.ACTIVE or binding.address is None:
        return
    verified = await team_service.get_verified_address(db, employee.id)
    if verified is not None and verified.address == binding.address:
        binding.status = ZnsBindingStatus.ACTIVE
        team_service.add_employee_entry(db, employee, "zns.confirmed")
        logger.info("ZNS address of employee %s is confirmed", employee.id)
