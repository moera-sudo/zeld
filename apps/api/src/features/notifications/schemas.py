# SPDX-License-Identifier: AGPL-3.0-or-later
from pydantic import BaseModel, Field


class NotificationStatus(BaseModel):
    configured: bool = Field(
        description="True when TELEGRAM_BOT_TOKEN and TELEGRAM_CHAT_ID are set in .env"
    )


class TestNotificationResult(NotificationStatus):
    delivered: bool = Field(description="Telegram has accepted the message")
