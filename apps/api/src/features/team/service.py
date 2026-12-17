# SPDX-License-Identifier: AGPL-3.0-or-later
# Employees of a company. Salaries live in the payroll feature.
import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from src.features.auth.service import CurrentAuth
from src.features.journal import service as journal_service
from src.features.team.constants import AddressStatus, EmployeeStatus
from src.features.team.exceptions import (
    EmployeeNotActiveError,
    EmployeeNotFoundError,
    EmployeeNotPausedError,
)
from src.features.team.models import Employee, EmployeeAddress
from src.features.team.schemas import CreateEmployeeRequest, UpdateEmployeeRequest


async def list_employees(
    db: AsyncSession, company_id: uuid.UUID, status: EmployeeStatus | None = None
) -> list[Employee]:
    query = select(Employee).where(Employee.company_id == company_id)
    if status:
        query = query.where(Employee.status == status)
    employees = await db.scalars(query)
    # Names are encrypted, so the database cannot sort them
    return sorted(employees, key=lambda employee: employee.full_name.casefold())


async def get_employee(
    db: AsyncSession, company_id: uuid.UUID, employee_id: uuid.UUID, *, lock: bool = False
) -> Employee:
    """An employee of another company looks the same as a missing one."""
    query = select(Employee).where(Employee.id == employee_id, Employee.company_id == company_id)
    if lock:
        # The employee may be already loaded, read it again under the lock
        query = query.with_for_update().execution_options(populate_existing=True)
    employee = await db.scalar(query)
    if employee is None:
        raise EmployeeNotFoundError
    return employee


async def get_verified_address(db: AsyncSession, employee_id: uuid.UUID) -> EmployeeAddress | None:
    """The only address that may receive payouts."""
    return await db.scalar(
        select(EmployeeAddress).where(
            EmployeeAddress.employee_id == employee_id,
            EmployeeAddress.status == AddressStatus.VERIFIED,
        )
    )


def add_employee_entry(
    db: AsyncSession,
    employee: Employee,
    action: str,
    user_id: uuid.UUID | None = None,
    details: dict[str, object] | None = None,
) -> None:
    """Journal entry about an employee, used by all features. Does not commit."""
    journal_service.add_entry(
        db,
        employee.company_id,
        action,
        user_id=user_id,
        entity="employee",
        entity_id=employee.id,
        details=details,
    )


async def create_employee(
    db: AsyncSession, auth: CurrentAuth, data: CreateEmployeeRequest
) -> Employee:
    employee = Employee(company_id=auth.company.id, **data.model_dump())
    db.add(employee)
    await db.flush()
    add_employee_entry(db, employee, "employee.created", auth.user.id)
    await db.commit()
    return employee


async def update_employee(
    db: AsyncSession, auth: CurrentAuth, employee_id: uuid.UUID, data: UpdateEmployeeRequest
) -> Employee:
    """Only the passed fields are changed."""
    employee = await get_employee(db, auth.company.id, employee_id)
    changes = data.model_dump(exclude_unset=True)
    if not changes:
        return employee
    for field, value in changes.items():
        setattr(employee, field, value)
    add_employee_entry(db, employee, "employee.updated", auth.user.id, {"fields": sorted(changes)})
    await db.commit()
    return employee


async def pause_employee(db: AsyncSession, auth: CurrentAuth, employee_id: uuid.UUID) -> Employee:
    """Payouts to the employee stop, payouts to the others go on."""
    employee = await get_employee(db, auth.company.id, employee_id, lock=True)
    if employee.status is not EmployeeStatus.ACTIVE:
        raise EmployeeNotActiveError
    employee.status = EmployeeStatus.PAUSED
    add_employee_entry(db, employee, "employee.paused", auth.user.id)
    await db.commit()
    return employee


async def resume_employee(db: AsyncSession, auth: CurrentAuth, employee_id: uuid.UUID) -> Employee:
    """Without a confirmed address the employee has to finish the check first."""
    employee = await get_employee(db, auth.company.id, employee_id, lock=True)
    if employee.status is not EmployeeStatus.PAUSED:
        raise EmployeeNotPausedError
    # The address may have been changed during the pause
    has_address = await get_verified_address(db, employee.id) is not None
    employee.status = EmployeeStatus.ACTIVE if has_address else EmployeeStatus.PENDING_VERIFICATION
    add_employee_entry(db, employee, "employee.resumed", auth.user.id)
    await db.commit()
    return employee
