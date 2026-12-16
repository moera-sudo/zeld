# SPDX-License-Identifier: AGPL-3.0-or-later
from enum import StrEnum
from functools import lru_cache
from typing import Literal

from pydantic import SecretStr, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Environment(StrEnum):
    DEVELOPMENT = "development"
    PRODUCTION = "production"


class Settings(BaseSettings):
    """Process configuration. Values come only from environment variables."""

    model_config = SettingsConfigDict(extra="ignore")

    environment: Environment = Environment.DEVELOPMENT
    log_level: Literal["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"] = "INFO"

    database_url: SecretStr
    # Comma-separated Fernet keys, newest first. Old keys stay in the list to read old rows
    field_encryption_keys: SecretStr

    # **Important: testnet is the only accepted value, mainnet needs an explicit decision
    zcash_network: Literal["testnet"] = "testnet"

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

    @property
    def encryption_keys(self) -> list[str]:
        raw = self.field_encryption_keys.get_secret_value()
        return [part.strip() for part in raw.split(",") if part.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()
