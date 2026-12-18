# SPDX-License-Identifier: AGPL-3.0-or-later
# Sign-in, token refresh, sign-out and the current user.
from fastapi import APIRouter, Cookie, Depends, Response, status
from sqlalchemy.ext.asyncio import AsyncSession

from src.config.database import get_db
from src.dependencies import get_auth
from src.exceptions import UnauthorizedError, error_responses, private_validation
from src.features.auth import service as auth_service
from src.features.auth.config import auth_settings
from src.features.auth.exceptions import (
    InvalidCredentialsError,
    SessionExpiredError,
    TooManyAttemptsError,
    WrongPasswordError,
)
from src.features.auth.schemas import (
    LoginRequest,
    MeCompany,
    MeResponse,
    PasswordConfirmRequest,
    PasswordConfirmResponse,
    TokenResponse,
)
from src.features.auth.service import CurrentAuth
from src.features.auth.utils import build_token_response, delete_refresh_cookie

router = APIRouter(prefix="/auth", tags=["Authentication"])

refresh_cookie = Cookie(
    default=None, alias=auth_settings.refresh_cookie_name, include_in_schema=False
)


@router.post(
    "/login",
    response_model=TokenResponse,
    summary="Sign in",
    description=(
        "Common for the accountant and employees. Returns a short-lived access token and sets the "
        "refresh token in an HttpOnly cookie. Several failed attempts lock the login for a while, "
        "every next one makes the delay longer."
    ),
    responses=error_responses(InvalidCredentialsError, TooManyAttemptsError),
)
@private_validation(InvalidCredentialsError)
async def login(
    payload: LoginRequest, response: Response, db: AsyncSession = Depends(get_db)
) -> TokenResponse:
    tokens = await auth_service.login(db, payload.login, payload.password)
    return build_token_response(response, tokens)


@router.post(
    "/refresh",
    response_model=TokenResponse,
    summary="Get a new access token",
    description=(
        "Uses the refresh cookie and replaces it. Using an old refresh token again revokes the "
        "whole session."
    ),
    responses=error_responses(SessionExpiredError),
)
async def refresh(
    response: Response,
    refresh_token: str | None = refresh_cookie,
    db: AsyncSession = Depends(get_db),
) -> TokenResponse:
    tokens = await auth_service.refresh(db, refresh_token or "")
    return build_token_response(response, tokens)


@router.post(
    "/logout",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Sign out on this device",
    description="Revokes the session immediately and removes the cookie. Always succeeds.",
)
async def logout(
    response: Response,
    refresh_token: str | None = refresh_cookie,
    db: AsyncSession = Depends(get_db),
) -> None:
    await auth_service.logout(db, refresh_token)
    delete_refresh_cookie(response)


@router.get(
    "/me",
    response_model=MeResponse,
    summary="Get the current user",
    description="The role decides which part of the interface is shown.",
    responses=error_responses(UnauthorizedError),
)
async def get_me(auth: CurrentAuth = Depends(get_auth)) -> MeResponse:
    return MeResponse(
        id=auth.user.id,
        login=auth.user.login,
        role=auth.role,
        company=MeCompany(id=auth.company.id, name=auth.company.name),
    )


@router.post(
    "/password/confirm",
    response_model=PasswordConfirmResponse,
    summary="Confirm the password before a sensitive action",
    description=(
        "Call it after `password_confirmation_required`, then repeat the original request. "
        "Failed attempts share the limit with signing in."
    ),
    responses=error_responses(UnauthorizedError, WrongPasswordError, TooManyAttemptsError),
)
@private_validation(WrongPasswordError)
async def confirm_password(
    payload: PasswordConfirmRequest,
    auth: CurrentAuth = Depends(get_auth),
    db: AsyncSession = Depends(get_db),
) -> PasswordConfirmResponse:
    await auth_service.confirm_password(db, auth, payload.password)
    return PasswordConfirmResponse(expires_in=auth_settings.password_confirm_expire_minutes * 60)
