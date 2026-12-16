# SPDX-License-Identifier: AGPL-3.0-or-later
# Settings of the setup wizard. Every field can be changed in .env.
from pydantic import Field

from src.config.settings import EnvSettings


class SetupSettings(EnvSettings):
    # The code looks like ABCD-EFGH-JKLM-NPQR. Shorter codes are easier to guess
    setup_code_groups: int = Field(default=4, ge=3, le=8)
    setup_code_group_length: int = Field(default=4, ge=4, le=8)
    # How many seed words the accountant types to prove that the phrase is written down
    setup_min_confirmed_words: int = Field(default=3, ge=1, le=24)
    setup_url_check_timeout_seconds: float = Field(default=5, gt=0)


setup_settings = SetupSettings()
