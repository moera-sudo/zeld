# SPDX-License-Identifier: AGPL-3.0-or-later
# Settings of payroll: where exchange rates come from and how fresh they must be. Changed in .env.
from pydantic import Field

from src.config.settings import EnvSettings


class PayrollSettings(EnvSettings):
    rates_url: str = "https://api.coingecko.com/api/v3/simple/price"
    rates_timeout_seconds: float = Field(default=5, gt=0)
    # A rate fetched less than this ago is reused without asking again
    rates_cache_seconds: int = Field(default=30, ge=0)
    # **Important: an older market rate is refused, a payroll must not be paid at a stale price
    rates_max_age_seconds: int = Field(default=300, gt=0)
    # Tolerated clock difference with the rate source
    rates_max_future_seconds: int = Field(default=60, ge=0)
    # Local hour of the company payout day when the scheduler starts an approved period
    payout_start_hour: int = Field(default=9, ge=0, le=23)


payroll_settings = PayrollSettings()
