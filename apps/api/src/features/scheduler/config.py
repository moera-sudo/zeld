# SPDX-License-Identifier: AGPL-3.0-or-later
# Settings of the background scheduler. Every field can be changed in .env.
from pydantic import Field

from src.config.settings import EnvSettings


class SchedulerSettings(EnvSettings):
    # Off in tests, they call the cycle themselves
    scheduler_enabled: bool = True
    # How often approved periods, waiting bonuses and sent payouts are continued
    scheduler_interval_seconds: int = Field(default=60, ge=5)
    # ZNS names are checked less often, the indexer is a shared public service
    scheduler_zns_refresh_seconds: int = Field(default=3600, ge=60)


scheduler_settings = SchedulerSettings()
