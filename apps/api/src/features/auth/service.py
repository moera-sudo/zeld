# SPDX-License-Identifier: AGPL-3.0-or-later
# Sign-in, token refresh, sign-out and password checks.
import logging
import uuid
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta

from pydantic import SecretStr
from sqlalchemy import delete, select, update
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from src.features.auth.config import auth_settings
from src.features.auth.constants import Role
from src.features.auth.exceptions import (
    InvalidCredentialsError,
    LoginTakenError,
    SessionExpiredError,
    TooManyAttemptsError,
    WrongPasswordError,
)
from src.features.auth.models import CompanyMember, LoginThrottle, RefreshSession, User
from src.features.auth.utils import TokenPair, create_token_pair, parse_refresh_token
from src.features.team.models import Company
from src.utils.security import (
    generate_token,
    hash_password,
    hash_token,
    verify_password,
    verify_token,
)

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class CurrentAuth:
    """Who makes the request and on behalf of which company."""

    user: User
    role: Role
    company: Company
    login_session: RefreshSession


async def get_current_auth(
    db: AsyncSession, user_id: uuid.UUID, session_id: uuid.UUID
) -> CurrentAuth | None:
    # The session is checked in the database, so signing out works before the token expires
    result = await db.execute(
        select(User, CompanyMember.role, Company, RefreshSession)
        .join(RefreshSession, RefreshSession.user_id == User.id)
        .join(CompanyMember, CompanyMember.user_id == User.id)
        .join(Company, Company.id == CompanyMember.company_id)
        .where(
            User.id == user_id,
            User.is_active,
            RefreshSession.id == session_id,
            RefreshSession.revoked_at.is_(None),
            RefreshSession.expires_at > datetime.now(UTC),
        )
        # TODO - with several companies, use the one selected in the interface
        .order_by(CompanyMember.created_at)
        .limit(1)
    )
    row = result.one_or_none()
    return CurrentAuth(*row) if row else None


async def get_user_by_login(db: AsyncSession, login: str) -> User | None:
    return await db.scalar(select(User).where(User.login == login))


async def create_user(db: AsyncSession, login: str, password: SecretStr) -> User:
    """Does not commit, the caller saves the user together with its other changes."""
    if await get_user_by_login(db, login):
        raise LoginTakenError
    user = User(login=login, password_hash=await hash_password(password))
    db.add(user)
    try:
        await db.flush()
    except IntegrityError as exc:
        # Someone took the login after the check above
        raise LoginTakenError from exc
    return user


async def create_login_session(db: AsyncSession, user: User) -> TokenPair:
    """Does not commit. Call it only when the password has just been checked or set."""
    now = datetime.now(UTC)
    await db.execute(
        delete(RefreshSession).where(
            RefreshSession.user_id == user.id, RefreshSession.expires_at <= now
        )
    )
    secret = generate_token()
    login_session = RefreshSession(
        user_id=user.id,
        token_hash=hash_token(secret),
        rotated_at=now,
        expires_at=now + timedelta(days=auth_settings.refresh_token_expire_days),
        password_confirmed_at=now,
    )
    db.add(login_session)
    await db.flush()
    return create_token_pair(user.id, login_session.id, secret)


async def login(db: AsyncSession, login: str, password: SecretStr) -> TokenPair:
    user = await get_user_by_login(db, login)
    await check_password(db, login, password, user)
    if user is None:
        raise InvalidCredentialsError
    tokens = await create_login_session(db, user)
    await db.commit()
    logger.info("User signed in: %s", user.id)
    return tokens


async def refresh(db: AsyncSession, refresh_token: str) -> TokenPair:
    """Replace the refresh token. An old token is a sign of theft and ends the session."""
    parsed = parse_refresh_token(refresh_token)
    if parsed is None:
        raise SessionExpiredError
    session_id, secret = parsed

    # The row lock makes parallel refreshes wait for each other
    result = await db.execute(
        select(RefreshSession, User)
        .join(User, User.id == RefreshSession.user_id)
        .where(RefreshSession.id == session_id)
        .with_for_update(of=RefreshSession)
    )
    row = result.one_or_none()
    if row is None:
        raise SessionExpiredError
    login_session, user = row

    now = datetime.now(UTC)
    if login_session.revoked_at or login_session.expires_at <= now or not user.is_active:
        raise SessionExpiredError

    if not verify_token(secret, login_session.token_hash):
        if not _is_parallel_refresh(login_session, secret):
            # **Important: the token was copied, so both holders are signed out
            login_session.revoked_at = now
            await db.commit()
            logger.warning("Old refresh token was used, session revoked: user %s", user.id)
        raise SessionExpiredError

    new_secret = generate_token()
    login_session.previous_token_hash = login_session.token_hash
    login_session.token_hash = hash_token(new_secret)
    login_session.rotated_at = now
    login_session.expires_at = now + timedelta(days=auth_settings.refresh_token_expire_days)
    await db.commit()
    return create_token_pair(user.id, login_session.id, new_secret)


async def logout(db: AsyncSession, refresh_token: str | None) -> None:
    """An invalid token is ignored, there is nothing to sign out from."""
    parsed = parse_refresh_token(refresh_token or "")
    if parsed is None:
        return
    session_id, secret = parsed
    await db.execute(
        update(RefreshSession)
        .where(RefreshSession.id == session_id, RefreshSession.token_hash == hash_token(secret))
        .values(revoked_at=datetime.now(UTC))
    )
    await db.commit()


async def confirm_password(db: AsyncSession, auth: CurrentAuth, password: SecretStr) -> None:
    """Allow sensitive actions for a few minutes."""
    try:
        await check_password(db, auth.user.login, password, auth.user)
    except InvalidCredentialsError as exc:
        raise WrongPasswordError from exc
    auth.login_session.password_confirmed_at = datetime.now(UTC)
    await db.commit()


async def change_password(db: AsyncSession, user: User, password: SecretStr) -> None:
    """Set a new password and sign out every device. Does not commit."""
    user.password_hash = await hash_password(password)
    await db.execute(
        update(RefreshSession)
        .where(RefreshSession.user_id == user.id, RefreshSession.revoked_at.is_(None))
        .values(revoked_at=datetime.now(UTC))
    )
    await db.execute(delete(LoginThrottle).where(LoginThrottle.login == user.login))


async def check_password(
    db: AsyncSession, login: str, password: SecretStr, user: User | None
) -> None:
    """Limits the number of attempts. Unknown logins are counted too, so they look the same."""
    throttle = await _lock_login_throttle(db, login)
    now = datetime.now(UTC)
    if throttle.locked_until and throttle.locked_until > now:
        raise TooManyAttemptsError(throttle.locked_until - now)

    password_hash = user.password_hash if user and user.is_active else None
    if await verify_password(password, password_hash):
        await db.delete(throttle)
        return

    throttle.failed_attempts += 1
    if throttle.failed_attempts >= auth_settings.login_max_attempts:
        throttle.locked_until = now + _get_lock_time(throttle.failed_attempts)
        logger.warning("Sign-in is locked after failed attempts")
    await db.commit()
    raise InvalidCredentialsError


async def _lock_login_throttle(db: AsyncSession, login: str) -> LoginThrottle:
    # The row lock makes parallel guesses wait for each other
    await db.execute(
        insert(LoginThrottle).values(login=login, failed_attempts=0).on_conflict_do_nothing()
    )
    result = await db.scalars(
        select(LoginThrottle).where(LoginThrottle.login == login).with_for_update()
    )
    return result.one()


def _get_lock_time(failed_attempts: int) -> timedelta:
    # The power is limited, otherwise the number becomes too large for timedelta
    extra_attempts = min(failed_attempts - auth_settings.login_max_attempts, 10)
    minutes = auth_settings.login_lock_minutes * 2**extra_attempts
    return timedelta(minutes=min(minutes, auth_settings.login_max_lock_minutes))


def _is_parallel_refresh(login_session: RefreshSession, secret: str) -> bool:
    """Another tab has replaced the token a moment ago."""
    if login_session.previous_token_hash is None:
        return False
    is_previous = verify_token(secret, login_session.previous_token_hash)
    age = datetime.now(UTC) - login_session.rotated_at
    return is_previous and age <= timedelta(seconds=auth_settings.refresh_race_seconds)
