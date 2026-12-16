# SPDX-License-Identifier: AGPL-3.0-or-later
# Settings of the auth feature. Every field can be changed in .env, e.g. LOGIN_MAX_ATTEMPTS.
from typing import Literal

from pydantic import Field, SecretStr

from src.config.settings import EnvSettings


class AuthSettings(EnvSettings):
    # Signs access tokens, changing it signs everyone out
    jwt_secret: SecretStr = Field(min_length=32)
    jwt_algorithm: Literal["HS256", "HS384", "HS512"] = "HS256"

    access_token_expire_minutes: int = Field(default=15, gt=0)
    refresh_token_expire_days: int = Field(default=7, gt=0)
    # Two browser tabs may refresh at the same moment, within this time it is not a theft
    refresh_race_seconds: int = Field(default=10, ge=0)
    # How long a typed password allows sensitive actions, e.g. payroll approval
    password_confirm_expire_minutes: int = Field(default=5, gt=0)

    # After the last attempt the login is locked, every next failure doubles the time
    login_max_attempts: int = Field(default=5, gt=0)
    login_lock_minutes: int = Field(default=1, gt=0)
    login_max_lock_minutes: int = Field(default=15, gt=0)

    refresh_cookie_name: str = "zeld_refresh"
    # **Important: must match the path of the auth router, otherwise the browser hides the cookie
    refresh_cookie_path: str = "/api/auth"


auth_settings = AuthSettings()
