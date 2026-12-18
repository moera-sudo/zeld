# SPDX-License-Identifier: AGPL-3.0-or-later
# Settings of the ZNS (Zcash Names) resolver. Every field can be changed in .env.
from typing import Self

from pydantic import Field, model_validator

from src.config.settings import EnvSettings, get_settings
from src.features.zns.constants import ZnsBackend


class ZnsSettings(EnvSettings):
    # mock keeps names in memory, http asks the ZNS indexer
    zns_backend: ZnsBackend = ZnsBackend.MOCK
    # Testnet indexer. The path gets the URL-encoded name and returns JSON with `address`
    zns_indexer_url: str = "https://light.zcash.me/zns-testnet"
    zns_resolve_path: str = "/v1/resolve/{name}"
    zns_timeout_seconds: float = Field(default=10, gt=0)

    @model_validator(mode="after")
    def check_backend(self) -> Self:
        if self.zns_backend is ZnsBackend.MOCK and get_settings().is_production:
            raise ValueError("The mock ZNS resolver is not allowed in production")
        if "{name}" not in self.zns_resolve_path:
            raise ValueError("ZNS_RESOLVE_PATH must contain {name}")
        return self


zns_settings = ZnsSettings()
