# SPDX-License-Identifier: AGPL-3.0-or-later
# Settings of the ZNS (Zcash Names) resolver. Every field can be changed in .env.
from typing import Self

from pydantic import Field, model_validator

from src.config.settings import EnvSettings, get_settings
from src.features.zns.constants import ZnsBackend


class ZnsSettings(EnvSettings):
    # http asks the ZNS indexer, mock keeps names in memory for development and tests
    zns_backend: ZnsBackend = ZnsBackend.HTTP
    # JSON-RPC endpoint of the testnet indexer
    zns_indexer_url: str = "https://light.zcash.me/zns-testnet"
    zns_timeout_seconds: float = Field(default=10, gt=0)
    # Names per list_names request, the indexer allows up to 500
    zns_page_size: int = Field(default=500, ge=1, le=500)
    # Protects against an indexer that never ends the list
    zns_max_names: int = Field(default=100_000, ge=1)
    # The downloaded list is reused for so long, a check of all employees downloads it once
    zns_cache_seconds: int = Field(default=60, ge=0)
    # When set, an indexer that reports another registry viewing key is not trusted
    zns_registry_viewing_key: str | None = None

    @model_validator(mode="after")
    def check_backend(self) -> Self:
        if self.zns_backend is ZnsBackend.MOCK and get_settings().is_production:
            raise ValueError("The mock ZNS resolver is not allowed in production")
        return self


zns_settings = ZnsSettings()
