# SPDX-License-Identifier: AGPL-3.0-or-later
import uuid
from dataclasses import dataclass
from datetime import UTC, datetime

import jwt

from src.config import get_settings
from src.features.auth.constants import ACCESS_TOKEN_TTL, JWT_ALGORITHM


@dataclass(frozen=True)
class AccessClaims:
    user_id: uuid.UUID
    session_id: uuid.UUID


def create_access_token(user_id: uuid.UUID, session_id: uuid.UUID) -> str:
    now = datetime.now(UTC)
    payload = {
        "sub": str(user_id),
        "sid": str(session_id),
        "iat": now,
        "exp": now + ACCESS_TOKEN_TTL,
    }
    return jwt.encode(payload, get_settings().jwt_secret.get_secret_value(), JWT_ALGORITHM)


def read_access_token(token: str) -> AccessClaims | None:
    """Return None for any invalid token, the reason must not be shown to the client."""
    try:
        payload = jwt.decode(
            token,
            get_settings().jwt_secret.get_secret_value(),
            algorithms=[JWT_ALGORITHM],
            options={"require": ["sub", "sid", "exp"]},
        )
        return AccessClaims(uuid.UUID(payload["sub"]), uuid.UUID(payload["sid"]))
    except jwt.InvalidTokenError, ValueError:
        return None


def split_refresh_token(token: str) -> tuple[uuid.UUID, str] | None:
    session_id, separator, secret = token.partition(".")
    try:
        return (uuid.UUID(session_id), secret) if separator and secret else None
    except ValueError:
        return None
