# SPDX-License-Identifier: AGPL-3.0-or-later
# Global FastAPI dependencies shared by several features.
from datetime import UTC, datetime, timedelta

from fastapi import Depends, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.ext.asyncio import AsyncSession

from src.config.database import get_db
from src.exceptions import UnauthorizedError
from src.features.auth import service as auth_service
from src.features.auth.config import auth_settings
from src.features.auth.constants import Role
from src.features.auth.exceptions import (
    AccountantOnlyError,
    EmployeeOnlyError,
    PasswordConfirmationRequiredError,
)
from src.features.auth.service import CurrentAuth
from src.features.auth.utils import decode_access_token
from src.wallet.client import WalletClient

# auto_error=False: the 401 is built here in the common error format
bearer_scheme = HTTPBearer(auto_error=False, description="Access token from /api/auth/login")


def get_wallet(request: Request) -> WalletClient:
    return request.state.wallet


async def get_auth(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    db: AsyncSession = Depends(get_db),
) -> CurrentAuth:
    """Any signed-in user. Gives the user, the role and the current company."""
    claims = decode_access_token(credentials.credentials) if credentials else None
    if claims is None:
        raise UnauthorizedError
    auth = await auth_service.get_current_auth(db, claims.user_id, claims.session_id)
    if auth is None:
        raise UnauthorizedError
    return auth


async def require_accountant(auth: CurrentAuth = Depends(get_auth)) -> CurrentAuth:
    if auth.role is not Role.ACCOUNTANT:
        raise AccountantOnlyError
    return auth


async def require_employee(auth: CurrentAuth = Depends(get_auth)) -> CurrentAuth:
    """The endpoint must still filter rows by auth.user.id."""
    if auth.role is not Role.EMPLOYEE:
        raise EmployeeOnlyError
    return auth


async def require_recent_password(auth: CurrentAuth = Depends(get_auth)) -> CurrentAuth:
    """For payroll approval and address changes, see POST /api/auth/password/confirm."""
    allowed_for = timedelta(minutes=auth_settings.password_confirm_expire_minutes)
    if datetime.now(UTC) - auth.login_session.password_confirmed_at > allowed_for:
        raise PasswordConfirmationRequiredError
    return auth


async def require_recent_accountant(
    auth: CurrentAuth = Depends(require_accountant),
) -> CurrentAuth:
    """Require an accountant with a recently confirmed password for money movement."""
    allowed_for = timedelta(minutes=auth_settings.password_confirm_expire_minutes)
    if datetime.now(UTC) - auth.login_session.password_confirmed_at > allowed_for:
        raise PasswordConfirmationRequiredError
    return auth
