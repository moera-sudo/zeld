# SPDX-License-Identifier: AGPL-3.0-or-later
# Access tokens (JWT), refresh tokens and the refresh cookie.
import uuid
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta

import jwt
from fastapi import Response

from src.config.settings import get_settings
from src.features.auth.config import auth_settings
from src.features.auth.schemas import TokenResponse


@dataclass(frozen=True)
class AccessClaims:
    user_id: uuid.UUID
    session_id: uuid.UUID


@dataclass(frozen=True)
class TokenPair:
    access_token: str
    refresh_token: str


def create_access_token(user_id: uuid.UUID, session_id: uuid.UUID) -> str:
    now = datetime.now(UTC)
    payload = {
        "sub": str(user_id),
        "sid": str(session_id),
        "iat": now,
        "exp": now + timedelta(minutes=auth_settings.access_token_expire_minutes),
    }
    secret = auth_settings.jwt_secret.get_secret_value()
    return jwt.encode(payload, secret, auth_settings.jwt_algorithm)


def decode_access_token(token: str) -> AccessClaims | None:
    """None for any invalid token, the client must not learn the reason."""
    try:
        payload = jwt.decode(
            token,
            auth_settings.jwt_secret.get_secret_value(),
            algorithms=[auth_settings.jwt_algorithm],
            options={"require": ["sub", "sid", "exp"]},
        )
        return AccessClaims(uuid.UUID(payload["sub"]), uuid.UUID(payload["sid"]))
    except jwt.InvalidTokenError, ValueError:
        return None


def create_token_pair(user_id: uuid.UUID, session_id: uuid.UUID, secret: str) -> TokenPair:
    access_token = create_access_token(user_id, session_id)
    return TokenPair(access_token=access_token, refresh_token=f"{session_id}.{secret}")


def parse_refresh_token(token: str) -> tuple[uuid.UUID, str] | None:
    """Split a refresh token into the session id and its secret."""
    session_id, _, secret = token.partition(".")
    try:
        return (uuid.UUID(session_id), secret) if secret else None
    except ValueError:
        return None


def build_token_response(response: Response, tokens: TokenPair) -> TokenResponse:
    """The access token goes to the body, the refresh token to a cookie hidden from scripts."""
    response.set_cookie(
        auth_settings.refresh_cookie_name,
        tokens.refresh_token,
        max_age=auth_settings.refresh_token_expire_days * 24 * 60 * 60,
        path=auth_settings.refresh_cookie_path,
        httponly=True,
        # Browsers drop Secure cookies on plain HTTP, which is allowed only in development
        secure=get_settings().is_production,
        samesite="strict",
    )
    response.headers["Cache-Control"] = "no-store"
    return TokenResponse(
        access_token=tokens.access_token,
        expires_in=auth_settings.access_token_expire_minutes * 60,
    )


def delete_refresh_cookie(response: Response) -> None:
    response.delete_cookie(
        auth_settings.refresh_cookie_name,
        path=auth_settings.refresh_cookie_path,
        httponly=True,
        secure=get_settings().is_production,
        samesite="strict",
    )
