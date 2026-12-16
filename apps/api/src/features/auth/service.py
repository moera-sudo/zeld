# SPDX-License-Identifier: AGPL-3.0-or-later
import logging
import uuid
from dataclasses import dataclass
from datetime import UTC, datetime

from pydantic import SecretStr
from sqlalchemy import delete, select, update
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from src.core.security import (
    generate_token,
    hash_password,
    hash_token,
    tokens_match,
    verify_password,
)
from src.features.auth.constants import (
    LOCK_STEP,
    MAX_FAILED_ATTEMPTS,
    MAX_LOCK,
    REFRESH_RACE_WINDOW,
    REFRESH_TOKEN_TTL,
)
from src.features.auth.exceptions import (
    InvalidCredentialsError,
    LoginTakenError,
    SessionExpiredError,
    TooManyAttemptsError,
    WrongPasswordError,
)
from src.features.auth.models import LoginThrottle, RefreshSession, User
from src.features.auth.utils import create_access_token, split_refresh_token

logger = logging.getLogger(__name__)

# Hash of a random string. Verifying it makes an unknown login as slow as a wrong password
_DUMMY_HASH = (
    "$argon2id$v=19$m=65536,t=3,p=4$c29tZXNhbHRzb21lc2FsdA$"
    "RdescudvJCsgt3ub+b7dWRWJTmaaJObG3VOQ6XKBGxQ"
)


@dataclass(frozen=True)
class IssuedTokens:
    access_token: str
    refresh_token: str


async def create_user(session: AsyncSession, login: str, password: SecretStr) -> User:
    """Add a user to the caller's transaction."""
    if await session.scalar(select(User.id).where(User.login == login)):
        raise LoginTakenError
    user = User(login=login, password_hash=await hash_password(password))
    session.add(user)
    await session.flush()
    return user


async def open_session(session: AsyncSession, user: User) -> IssuedTokens:
    """Start a session in the caller's transaction. The password has just been checked."""
    now = datetime.now(UTC)
    await session.execute(
        delete(RefreshSession).where(
            RefreshSession.user_id == user.id, RefreshSession.expires_at <= now
        )
    )
    secret = generate_token()
    refresh_session = RefreshSession(
        user_id=user.id,
        token_hash=hash_token(secret),
        rotated_at=now,
        expires_at=now + REFRESH_TOKEN_TTL,
        password_confirmed_at=now,
    )
    session.add(refresh_session)
    await session.flush()
    return _tokens(user.id, refresh_session.id, secret)


async def login(session: AsyncSession, login: str, password: SecretStr) -> IssuedTokens:
    user = await session.scalar(select(User).where(User.login == login))
    active = user if user and user.is_active else None
    await _check_password(session, login, password, active)
    assert active is not None  # noqa: S101
    tokens = await open_session(session, active)
    await session.commit()
    logger.info("User signed in", extra={"user_id": active.id})
    return tokens


async def confirm_password(
    session: AsyncSession, user: User, refresh_session: RefreshSession, password: SecretStr
) -> None:
    try:
        await _check_password(session, user.login, password, user)
    except InvalidCredentialsError as exc:
        raise WrongPasswordError from exc
    refresh_session.password_confirmed_at = datetime.now(UTC)
    await session.commit()


async def refresh(session: AsyncSession, refresh_token: str) -> IssuedTokens:
    parsed = split_refresh_token(refresh_token)
    if parsed is None:
        raise SessionExpiredError
    session_id, secret = parsed
    row = (
        await session.execute(
            select(RefreshSession, User)
            .join(User, User.id == RefreshSession.user_id)
            .where(RefreshSession.id == session_id)
            .with_for_update(of=RefreshSession)
        )
    ).one_or_none()
    if row is None:
        raise SessionExpiredError
    refresh_session, user = row
    now = datetime.now(UTC)
    if refresh_session.revoked_at or refresh_session.expires_at <= now or not user.is_active:
        raise SessionExpiredError

    if not tokens_match(secret, refresh_session.token_hash):
        previous = refresh_session.previous_token_hash
        is_race = (
            previous is not None
            and tokens_match(secret, previous)
            and now - refresh_session.rotated_at <= REFRESH_RACE_WINDOW
        )
        if not is_race:
            # **Important: an old token came back, so it was copied. Both holders are signed out
            refresh_session.revoked_at = now
            await session.commit()
            logger.warning("Refresh token reuse, session revoked", extra={"user_id": user.id})
        raise SessionExpiredError

    new_secret = generate_token()
    refresh_session.previous_token_hash = refresh_session.token_hash
    refresh_session.token_hash = hash_token(new_secret)
    refresh_session.rotated_at = now
    refresh_session.expires_at = now + REFRESH_TOKEN_TTL
    await session.commit()
    return _tokens(user.id, refresh_session.id, new_secret)


async def logout(session: AsyncSession, refresh_token: str | None) -> None:
    """Revoke the session of a valid token. Anything else is ignored, the cookie goes anyway."""
    parsed = split_refresh_token(refresh_token or "")
    if parsed is None:
        return
    session_id, secret = parsed
    await session.execute(
        update(RefreshSession)
        .where(RefreshSession.id == session_id, RefreshSession.token_hash == hash_token(secret))
        .values(revoked_at=datetime.now(UTC))
    )
    await session.commit()


async def set_password(session: AsyncSession, user: User, password: SecretStr) -> None:
    """Change the password and sign out every device, in the caller's transaction."""
    user.password_hash = await hash_password(password)
    await revoke_all_sessions(session, user.id)
    await session.execute(delete(LoginThrottle).where(LoginThrottle.login == user.login))


async def revoke_all_sessions(session: AsyncSession, user_id: uuid.UUID) -> None:
    await session.execute(
        update(RefreshSession)
        .where(RefreshSession.user_id == user_id, RefreshSession.revoked_at.is_(None))
        .values(revoked_at=datetime.now(UTC))
    )


def _tokens(user_id: uuid.UUID, session_id: uuid.UUID, secret: str) -> IssuedTokens:
    return IssuedTokens(
        access_token=create_access_token(user_id, session_id),
        refresh_token=f"{session_id}.{secret}",
    )


async def _check_password(
    session: AsyncSession, login: str, password: SecretStr, user: User | None
) -> None:
    """Verify the password with a limit on attempts. A failure is committed immediately."""
    await session.execute(
        insert(LoginThrottle).values(login=login, failed_attempts=0).on_conflict_do_nothing()
    )
    # The row lock makes parallel guesses wait for each other
    throttle = (
        await session.scalars(
            select(LoginThrottle).where(LoginThrottle.login == login).with_for_update()
        )
    ).one()
    now = datetime.now(UTC)
    if throttle.locked_until and throttle.locked_until > now:
        raise TooManyAttemptsError(throttle.locked_until - now)

    matches = await verify_password(password, user.password_hash if user else _DUMMY_HASH)
    if matches and user:
        await session.delete(throttle)
        return

    throttle.failed_attempts += 1
    if (extra := throttle.failed_attempts - MAX_FAILED_ATTEMPTS) >= 0:
        throttle.locked_until = now + min(LOCK_STEP * 2 ** min(extra, 10), MAX_LOCK)
        logger.warning("Sign-in is locked after failed attempts")
    await session.commit()
    raise InvalidCredentialsError
