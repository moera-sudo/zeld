# SPDX-License-Identifier: AGPL-3.0-or-later
import asyncio
import hashlib
import hmac
import secrets

from argon2 import PasswordHasher
from argon2.exceptions import VerificationError
from pydantic import SecretStr

_hasher = PasswordHasher()


async def hash_password(password: SecretStr) -> str:
    # Argon2 is slow on purpose, a thread keeps the event loop responsive
    return await asyncio.to_thread(_hasher.hash, password.get_secret_value())


async def verify_password(password: SecretStr, password_hash: str) -> bool:
    try:
        return await asyncio.to_thread(_hasher.verify, password_hash, password.get_secret_value())
    except VerificationError:
        return False


def generate_token() -> str:
    return secrets.token_urlsafe(32)


def hash_token(token: str) -> str:
    """Fast hash for random high-entropy tokens only. Passwords must use hash_password."""
    return hashlib.sha256(token.encode()).hexdigest()


def tokens_match(token: str, token_hash: str) -> bool:
    return hmac.compare_digest(hash_token(token), token_hash)
