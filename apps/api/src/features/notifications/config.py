# SPDX-License-Identifier: AGPL-3.0-or-later
# Settings of Telegram notifications for the accountant. Every field can be changed in .env.
from pydantic import Field, SecretStr

from src.config.settings import EnvSettings


class NotificationSettings(EnvSettings):
    # Both empty: notifications are off and nothing is sent anywhere
    telegram_bot_token: SecretStr | None = None
    # Chat of the accountant, a number or @channel_name
    telegram_chat_id: str | None = None
    telegram_api_url: str = "https://api.telegram.org"
    telegram_timeout_seconds: float = Field(default=5, gt=0)

    @property
    def telegram_enabled(self) -> bool:
        token = self.telegram_bot_token.get_secret_value() if self.telegram_bot_token else ""
        return bool(token and self.telegram_chat_id)


notification_settings = NotificationSettings()
