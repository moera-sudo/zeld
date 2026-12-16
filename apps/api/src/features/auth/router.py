# SPDX-License-Identifier: AGPL-3.0-or-later
from http import HTTPStatus
from typing import Annotated

from fastapi import APIRouter, Cookie, Response

from src.config import get_settings
from src.core.db import SessionDep
from src.core.exceptions import UnauthorizedError, error_responses
from src.features.auth import service
from src.features.auth.constants import (
    ACCESS_TOKEN_TTL,
    RECENT_PASSWORD_TTL,
    REFRESH_COOKIE,
    REFRESH_COOKIE_PATH,
    REFRESH_TOKEN_TTL,
)
from src.features.auth.dependencies import AuthDep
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
from src.features.auth.service import IssuedTokens

router = APIRouter(prefix="/auth", tags=["Authentication"])

RefreshCookie = Annotated[str | None, Cookie(alias=REFRESH_COOKIE, include_in_schema=False)]


def token_response(response: Response, tokens: IssuedTokens) -> TokenResponse:
    """Put the refresh token into a cookie that scripts cannot read."""
    response.set_cookie(
        REFRESH_COOKIE,
        tokens.refresh_token,
        max_age=int(REFRESH_TOKEN_TTL.total_seconds()),
        path=REFRESH_COOKIE_PATH,
        httponly=True,
        secure=get_settings().secure_cookies,
        samesite="strict",
    )
    response.headers["Cache-Control"] = "no-store"
    return TokenResponse(
        access_token=tokens.access_token, expires_in=int(ACCESS_TOKEN_TTL.total_seconds())
    )


@router.post(
    "/login",
    response_model=TokenResponse,
    summary="Sign in",
    description=(
        "Common for the accountant and employees. Returns a 15-minute access token and sets the "
        "refresh token in an HttpOnly cookie. Five failed attempts lock the login for a minute, "
        "every next one doubles the delay up to 15 minutes."
    ),
    responses=error_responses(InvalidCredentialsError, TooManyAttemptsError),
)
async def login(body: LoginRequest, session: SessionDep, response: Response) -> TokenResponse:
    return token_response(response, await service.login(session, body.login, body.password))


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
    session: SessionDep, response: Response, refresh_token: RefreshCookie = None
) -> TokenResponse:
    if refresh_token is None:
        raise SessionExpiredError
    return token_response(response, await service.refresh(session, refresh_token))


@router.post(
    "/logout",
    status_code=HTTPStatus.NO_CONTENT,
    summary="Sign out on this device",
    description="Revokes the session immediately and removes the cookie. Always succeeds.",
)
async def logout(
    session: SessionDep, response: Response, refresh_token: RefreshCookie = None
) -> None:
    await service.logout(session, refresh_token)
    response.delete_cookie(
        REFRESH_COOKIE,
        path=REFRESH_COOKIE_PATH,
        httponly=True,
        secure=get_settings().secure_cookies,
        samesite="strict",
    )


@router.get(
    "/me",
    response_model=MeResponse,
    summary="Get the current user",
    description="The role decides which part of the interface is shown.",
    responses=error_responses(UnauthorizedError),
)
async def me(auth: AuthDep) -> MeResponse:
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
async def confirm_password(
    body: PasswordConfirmRequest, auth: AuthDep, session: SessionDep
) -> PasswordConfirmResponse:
    await service.confirm_password(session, auth.user, auth.refresh_session, body.password)
    return PasswordConfirmResponse(expires_in=int(RECENT_PASSWORD_TTL.total_seconds()))
