# SPDX-License-Identifier: AGPL-3.0-or-later
# One-time links for registration and password reset of employees.
import uuid
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta

from pydantic import SecretStr
from sqlalchemy import select, update
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from src.features.auth import service as auth_service
from src.features.auth.constants import Role
from src.features.auth.models import CompanyMember, User
from src.features.auth.service import CurrentAuth
from src.features.auth.utils import TokenPair
from src.features.invites.config import invite_settings
from src.features.invites.constants import InvitePurpose
from src.features.invites.exceptions import InvalidInviteError, PublicUrlMissingError
from src.features.invites.models import Invite
from src.features.invites.schemas import RegisterRequest, ResetPasswordRequest
from src.features.journal import service as journal_service
from src.features.team import service as team_service
from src.features.team.constants import EmployeeStatus
from src.features.team.models import Company, Employee
from src.utils.security import generate_token, hash_token


@dataclass(frozen=True)
class CreatedInvite:
    url: str
    purpose: InvitePurpose
    expires_at: datetime


@dataclass(frozen=True)
class StartedInvite:
    registration_token: str
    purpose: InvitePurpose
    company_name: str
    login: str | None


async def create_invite(
    db: AsyncSession, auth: CurrentAuth, employee_id: uuid.UUID
) -> CreatedInvite:
    """Any previous link of the employee stops working."""
    # **Important: the host comes only from the settings, a request header could be forged
    if auth.company.public_url is None:
        raise PublicUrlMissingError
    employee = await team_service.get_employee(db, auth.company.id, employee_id)
    purpose = _get_purpose(employee)

    token = generate_token()
    expires_at = datetime.now(UTC) + timedelta(minutes=invite_settings.invite_expire_minutes)
    values = {
        "token_hash": hash_token(token),
        "expires_at": expires_at,
        "registration_token_hash": None,
        "registration_expires_at": None,
    }
    await db.execute(
        insert(Invite)
        .values(id=uuid.uuid4(), employee_id=employee.id, **values)
        .on_conflict_do_update(index_elements=[Invite.employee_id], set_=values)
    )
    journal_service.add_entry(
        db,
        auth.company.id,
        "invite.created",
        user_id=auth.user.id,
        entity="employee",
        entity_id=employee.id,
        details={"purpose": purpose},
    )
    await db.commit()
    return CreatedInvite(f"{auth.company.public_url}/invite#{token}", purpose, expires_at)


async def start_invite(db: AsyncSession, token: SecretStr) -> StartedInvite:
    """Use up the link and give a longer-living token for the form."""
    now = datetime.now(UTC)
    registration_token = generate_token()
    form_time = timedelta(minutes=invite_settings.invite_registration_expire_minutes)
    # A single UPDATE, so only one of simultaneous requests finds the unused invite
    employee_id = await db.scalar(
        update(Invite)
        .where(
            Invite.token_hash == hash_token(token.get_secret_value()),
            Invite.expires_at > now,
            Invite.registration_token_hash.is_(None),
        )
        .values(
            registration_token_hash=hash_token(registration_token),
            registration_expires_at=now + form_time,
        )
        .returning(Invite.employee_id)
    )
    if employee_id is None:
        raise InvalidInviteError

    result = await db.execute(
        select(Employee, Company.name, User.login)
        .join(Company, Company.id == Employee.company_id)
        .outerjoin(User, User.id == Employee.user_id)
        .where(Employee.id == employee_id)
    )
    employee, company_name, login = result.one()
    _add_employee_entry(db, employee, "invite.used")
    await db.commit()
    return StartedInvite(registration_token, _get_purpose(employee), company_name, login)


async def register(db: AsyncSession, data: RegisterRequest) -> TokenPair:
    """Create the login of the employee. After an error the form can be sent again."""
    invite, employee = await _lock_started_invite(
        db, data.registration_token, InvitePurpose.REGISTRATION
    )
    user = await auth_service.create_user(db, data.login, data.password)
    db.add(CompanyMember(company_id=employee.company_id, user_id=user.id, role=Role.EMPLOYEE))
    employee.user_id = user.id
    employee.status = EmployeeStatus.PENDING_VERIFICATION
    return await _finish_invite(db, invite, employee, user, "employee.registered")


async def reset_password(db: AsyncSession, data: ResetPasswordRequest) -> TokenPair:
    """Set a new password and sign out the other devices of the employee."""
    invite, employee = await _lock_started_invite(
        db, data.registration_token, InvitePurpose.PASSWORD_RESET
    )
    user = await db.get_one(User, employee.user_id)
    await auth_service.change_password(db, user, data.password)
    return await _finish_invite(db, invite, employee, user, "employee.password_reset")


async def _lock_started_invite(
    db: AsyncSession, registration_token: SecretStr, purpose: InvitePurpose
) -> tuple[Invite, Employee]:
    # The row lock makes a repeated request wait, then it finds no invite
    invite = await db.scalar(
        select(Invite)
        .where(
            Invite.registration_token_hash == hash_token(registration_token.get_secret_value()),
            Invite.registration_expires_at > datetime.now(UTC),
        )
        .with_for_update()
    )
    if invite is None:
        raise InvalidInviteError
    employee = await db.get_one(Employee, invite.employee_id)
    if _get_purpose(employee) is not purpose:
        raise InvalidInviteError
    return invite, employee


async def _finish_invite(
    db: AsyncSession, invite: Invite, employee: Employee, user: User, action: str
) -> TokenPair:
    await db.delete(invite)
    _add_employee_entry(db, employee, action, user.id)
    tokens = await auth_service.create_login_session(db, user)
    await db.commit()
    return tokens


def _get_purpose(employee: Employee) -> InvitePurpose:
    return InvitePurpose.PASSWORD_RESET if employee.user_id else InvitePurpose.REGISTRATION


def _add_employee_entry(
    db: AsyncSession, employee: Employee, action: str, user_id: uuid.UUID | None = None
) -> None:
    journal_service.add_entry(
        db,
        employee.company_id,
        action,
        user_id=user_id,
        entity="employee",
        entity_id=employee.id,
    )
