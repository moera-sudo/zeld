# SPDX-License-Identifier: AGPL-3.0-or-later
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Annotated

from fastapi import Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy import select

from src.core.db import SessionDep
from src.core.exceptions import UnauthorizedError
from src.features.auth.constants import RECENT_PASSWORD_TTL, Role
from src.features.auth.exceptions import (
    AccountantOnlyError,
    EmployeeOnlyError,
    PasswordConfirmationRequiredError,
)
from src.features.auth.models import CompanyMember, RefreshSession, User
from src.features.auth.utils import read_access_token
from src.features.team.models import Company

_bearer = HTTPBearer(auto_error=False, description="Access token from /api/auth/login")


@dataclass(frozen=True)
class Auth:
    """Who makes the request and on behalf of which company."""

    user: User
    role: Role
    company: Company
    refresh_session: RefreshSession


async def get_auth(
    session: SessionDep,
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(_bearer)],
) -> Auth:
    claims = read_access_token(credentials.credentials) if credentials else None
    if claims is None:
        raise UnauthorizedError
    # The session is checked in the database, so signing out works before the token expires
    row = (
        await session.execute(
            select(User, CompanyMember.role, Company, RefreshSession)
            .join(RefreshSession, RefreshSession.user_id == User.id)
            .join(CompanyMember, CompanyMember.user_id == User.id)
            .join(Company, Company.id == CompanyMember.company_id)
            .where(
                User.id == claims.user_id,
                User.is_active,
                RefreshSession.id == claims.session_id,
                RefreshSession.revoked_at.is_(None),
                RefreshSession.expires_at > datetime.now(UTC),
            )
            # TODO - with several companies, use the one selected in the interface
            .order_by(CompanyMember.created_at)
            .limit(1)
        )
    ).one_or_none()
    if row is None:
        raise UnauthorizedError
    return Auth(user=row[0], role=row[1], company=row[2], refresh_session=row[3])


AuthDep = Annotated[Auth, Depends(get_auth)]


async def require_accountant(auth: AuthDep) -> Auth:
    if auth.role is not Role.ACCOUNTANT:
        raise AccountantOnlyError
    return auth


async def require_employee(auth: AuthDep) -> Auth:
    if auth.role is not Role.EMPLOYEE:
        raise EmployeeOnlyError
    return auth


async def require_recent_password(auth: AuthDep) -> Auth:
    """Protects payroll approval and address changes, see POST /api/auth/password/confirm."""
    if datetime.now(UTC) - auth.refresh_session.password_confirmed_at > RECENT_PASSWORD_TTL:
        raise PasswordConfirmationRequiredError
    return auth


async def get_current_user(auth: AuthDep) -> User:
    return auth.user


async def get_current_company(auth: AuthDep) -> Company:
    return auth.company


AccountantDep = Annotated[Auth, Depends(require_accountant)]
EmployeeDep = Annotated[Auth, Depends(require_employee)]
RecentPasswordDep = Annotated[Auth, Depends(require_recent_password)]
CurrentUserDep = Annotated[User, Depends(get_current_user)]
CurrentCompanyDep = Annotated[Company, Depends(get_current_company)]
