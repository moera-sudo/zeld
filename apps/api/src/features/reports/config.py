# SPDX-License-Identifier: AGPL-3.0-or-later
# Settings of reports. Every field can be changed in .env.
from decimal import Decimal

from pydantic import Field

from src.config.settings import EnvSettings


class ReportSettings(EnvSettings):
    # Default flat withholding rate of the tax estimate, the accountant may pass another one
    reports_tax_rate_percent: Decimal = Field(default=Decimal("10"), ge=0, le=100)
    reports_max_forecast_months: int = Field(default=24, ge=1)


report_settings = ReportSettings()
