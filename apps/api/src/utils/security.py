# SPDX-License-Identifier: AGPL-3.0-or-later
# Password hashing and random one-time tokens.
import asyncio
import hashlib
import hmac
import secrets

from argon2 import PasswordHasher
from argon2.exceptions import VerificationError
from pydantic import SecretStr

password_hasher = PasswordHasher()
# Checked when there is no user, so an unknown login takes as long as a wrong password
unknown_user_hash = password_hasher.hash(secrets.token_hex())


async def hash_password(password: SecretStr) -> str:
    # Argon2 is slow on purpose, a thread keeps the server responsive
    return await asyncio.to_thread(password_hasher.hash, password.get_secret_value())


async def verify_password(password: SecretStr, password_hash: str | None) -> bool:
    """Without a hash the answer is always False, but it takes the same time."""
    try:
        matches = await asyncio.to_thread(
            password_hasher.verify, password_hash or unknown_user_hash, password.get_secret_value()
        )
    except VerificationError:
        return False
    return matches and password_hash is not None


def generate_token() -> str:
    return secrets.token_urlsafe(32)


def hash_token(token: str) -> str:
    """Fast hash for long random tokens only, passwords need hash_password."""
    return hashlib.sha256(token.encode()).hexdigest()


def verify_token(token: str, token_hash: str) -> bool:
    return hmac.compare_digest(hash_token(token), token_hash)
