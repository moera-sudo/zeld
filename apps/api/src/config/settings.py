# SPDX-License-Identifier: AGPL-3.0-or-later
from enum import StrEnum
from functools import lru_cache
from pathlib import Path
from typing import Literal, Self

from pydantic import Field, SecretStr, field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Environment(StrEnum):
    DEVELOPMENT = "development"
    PRODUCTION = "production"


class WalletBackend(StrEnum):
    MOCK = "mock"
    HTTP = "http"


class Settings(BaseSettings):
    """Process configuration. Values come only from environment variables."""

    model_config = SettingsConfigDict(extra="ignore")

    environment: Environment = Environment.DEVELOPMENT
    log_level: Literal["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"] = "INFO"

    database_url: SecretStr
    # Comma-separated Fernet keys, newest first. Old keys stay in the list to read old rows
    field_encryption_keys: SecretStr

    # Signs access tokens. Changing it signs everyone out
    jwt_secret: SecretStr = Field(min_length=32)

    # **Important: testnet is the only accepted value, mainnet needs an explicit decision
    zcash_network: Literal["testnet"] = "testnet"

    wallet_backend: WalletBackend = WalletBackend.MOCK
    wallet_url: str = "http://wallet:8080"
    # Shared secret between the API and zeld-wallet, required for the http backend
    wallet_token: SecretStr | None = None
    wallet_timeout_seconds: float = Field(default=120, gt=0)

    # Mock only: 10 TAZ at start and a new block every 5 seconds
    wallet_mock_balance_zat: int = Field(default=1_000_000_000, ge=0)
    wallet_mock_block_seconds: float = Field(default=5, gt=0)
    # Without a file the mock forgets everything on restart
    wallet_mock_state_file: Path | None = None

    @field_validator("database_url")
    @classmethod
    def _use_async_driver(cls, value: SecretStr) -> SecretStr:
        # Accept the common postgresql:// form, the application itself always uses asyncpg
        scheme, separator, rest = value.get_secret_value().partition("://")
        if not separator or scheme not in {"postgres", "postgresql", "postgresql+asyncpg"}:
            raise ValueError("expected a postgresql:// URL")
        return SecretStr(f"postgresql+asyncpg://{rest}")

    @field_validator("field_encryption_keys")
    @classmethod
    def _require_keys(cls, value: SecretStr) -> SecretStr:
        if not any(part.strip() for part in value.get_secret_value().split(",")):
            raise ValueError("at least one key is required")
        return value

    @model_validator(mode="after")
    def _check_wallet(self) -> Self:
        if self.wallet_backend is WalletBackend.HTTP:
            if not self.wallet_token or not self.wallet_token.get_secret_value():
                raise ValueError("WALLET_TOKEN is required when WALLET_BACKEND=http")
        elif self.environment is Environment.PRODUCTION:
            raise ValueError("The mock wallet is not allowed in production")
        return self

    @property
    def secure_cookies(self) -> bool:
        # Browsers drop Secure cookies on plain HTTP, which is allowed only in development
        return self.environment is Environment.PRODUCTION

    @property
    def encryption_keys(self) -> list[str]:
        raw = self.field_encryption_keys.get_secret_value()
        return [part.strip() for part in raw.split(",") if part.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()
