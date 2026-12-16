# SPDX-License-Identifier: AGPL-3.0-or-later
# Settings of the invites feature. Every field can be changed in .env.
from pydantic import Field

from src.config.settings import EnvSettings


class InviteSettings(EnvSettings):
    # How long the link can be opened
    invite_expire_minutes: int = Field(default=5, gt=0)
    # How long the form can be filled in after the link was used
    invite_registration_expire_minutes: int = Field(default=30, gt=0)


invite_settings = InviteSettings()
