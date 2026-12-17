# SPDX-License-Identifier: AGPL-3.0-or-later
# Settings of the payouts feature. Every field can be changed in .env.
from pydantic import Field, model_validator

from src.config.settings import EnvSettings, get_settings


class PayoutSettings(EnvSettings):
    # After so many blocks a payout is final
    payout_confirmations: int = Field(default=3, ge=1)
    # A payout that stays in `sending` longer was interrupted, e.g. by a restart of the server
    payout_interrupted_after_seconds: int = Field(default=180, gt=0)

    @model_validator(mode="after")
    def check_interrupted_after(self) -> PayoutSettings:
        if self.payout_interrupted_after_seconds <= get_settings().wallet_timeout_seconds:
            raise ValueError("must be longer than WALLET_TIMEOUT_SECONDS")
        return self


payout_settings = PayoutSettings()
