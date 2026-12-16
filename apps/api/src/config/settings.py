# SPDX-License-Identifier: AGPL-3.0-or-later
# Application settings. Values come from the environment or .env, otherwise the default is used.
import os
from enum import StrEnum
from functools import lru_cache
from pathlib import Path
from typing import Annotated, Literal, Self

from pydantic import Field, SecretStr, field_validator, model_validator
from pydantic_settings import BaseSettings, NoDecode, SettingsConfigDict


class Environment(StrEnum):
    DEVELOPMENT = "development"
    PRODUCTION = "production"


class WalletBackend(StrEnum):
    MOCK = "mock"
    HTTP = "http"


class EnvSettings(BaseSettings):
    """Base for all settings classes. A feature keeps its own class in its config.py."""

    # Commands run from apps/api, so this is .env in the repository root
    model_config = SettingsConfigDict(env_file=os.getenv("ENV_FILE", "../../.env"), extra="ignore")


class Settings(EnvSettings):
    environment: Environment = Environment.DEVELOPMENT
    log_level: Literal["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"] = "INFO"

    # Addresses of the web app allowed to call the API from a browser, comma-separated in .env
    # NoDecode: otherwise pydantic expects JSON here
    cors_origins: Annotated[list[str], NoDecode] = []

    database_url: SecretStr
    # Comma-separated Fernet keys, newest first. Old keys are needed to read old rows
    field_encryption_keys: SecretStr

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

    @property
    def is_production(self) -> bool:
        return self.environment is Environment.PRODUCTION

    @property
    def encryption_keys(self) -> list[str]:
        keys = self.field_encryption_keys.get_secret_value().split(",")
        return [key.strip() for key in keys if key.strip()]

    @field_validator("cors_origins", mode="before")
    @classmethod
    def split_cors_origins(cls, value: str | list[str]) -> list[str]:
        origins = value.split(",") if isinstance(value, str) else value
        origins = [origin.strip().rstrip("/") for origin in origins if origin.strip()]
        # **Important: requests carry the sign-in cookie, so any website must not be allowed
        if "*" in origins:
            raise ValueError("list the exact addresses instead of *")
        return origins

    @field_validator("database_url")
    @classmethod
    def use_async_driver(cls, value: SecretStr) -> SecretStr:
        # The common postgresql:// form is accepted, the application always uses asyncpg
        scheme, _, rest = value.get_secret_value().partition("://")
        if scheme not in {"postgres", "postgresql", "postgresql+asyncpg"} or not rest:
            raise ValueError("expected a postgresql:// URL")
        return SecretStr(f"postgresql+asyncpg://{rest}")

    @model_validator(mode="after")
    def check_encryption_keys(self) -> Self:
        if not self.encryption_keys:
            raise ValueError("FIELD_ENCRYPTION_KEYS needs at least one key")
        return self

    @model_validator(mode="after")
    def check_wallet(self) -> Self:
        if self.wallet_backend is WalletBackend.MOCK and self.is_production:
            raise ValueError("The mock wallet is not allowed in production")
        has_token = self.wallet_token and self.wallet_token.get_secret_value()
        if self.wallet_backend is WalletBackend.HTTP and not has_token:
            raise ValueError("WALLET_TOKEN is required when WALLET_BACKEND=http")
        return self


@lru_cache
def get_settings() -> Settings:
    return Settings()
