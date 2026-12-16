# SPDX-License-Identifier: AGPL-3.0-or-later
# Settings of the address check. Every field can be changed in .env.
from pydantic import Field

from src.config.settings import EnvSettings


class TeamSettings(EnvSettings):
    address_code_expire_minutes: int = Field(default=60, gt=0)
    address_code_max_attempts: int = Field(default=5, gt=0)
    # The test transfer is paid by the company, so employees cannot request it endlessly
    address_transfer_zat: int = Field(default=1_000, gt=0)
    address_transfer_cooldown_seconds: int = Field(default=60, ge=0)
    address_transfers_per_day: int = Field(default=5, gt=0)


team_settings = TeamSettings()
