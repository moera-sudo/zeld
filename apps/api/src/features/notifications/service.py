# SPDX-License-Identifier: AGPL-3.0-or-later
# Sends short notifications to the accountant. A failed notification never breaks a payout.
import logging
from functools import lru_cache
from typing import Protocol

import httpx

from src.features.notifications.config import NotificationSettings, notification_settings
from src.features.notifications.constants import MESSAGES, NotificationEvent

logger = logging.getLogger(__name__)


class Notifier(Protocol):
    @property
    def configured(self) -> bool: ...

    async def send(self, text: str) -> bool:
        """Deliver one message. Returns False instead of raising on any failure."""
        ...


class DisabledNotifier:
    configured = False

    async def send(self, text: str) -> bool:
        logger.debug("Notifications are off, message skipped")
        return False


class TelegramNotifier:
    configured = True

    def __init__(
        self, settings: NotificationSettings, transport: httpx.AsyncBaseTransport | None = None
    ) -> None:
        self._settings = settings
        # Tests pass a mock transport, otherwise the network is used
        self._transport = transport

    async def send(self, text: str) -> bool:
        token = self._settings.telegram_bot_token
        if token is None:
            return False
        # **Important: the URL holds the bot token, it is never logged
        url = f"{self._settings.telegram_api_url}/bot{token.get_secret_value()}/sendMessage"
        body = {"chat_id": self._settings.telegram_chat_id, "text": text}
        try:
            async with httpx.AsyncClient(
                timeout=self._settings.telegram_timeout_seconds, transport=self._transport
            ) as client:
                response = await client.post(url, json=body)
        except httpx.HTTPError as exc:
            logger.warning("Telegram notification failed: %s", type(exc).__name__)
            return False
        if response.is_success:
            logger.info("Telegram notification delivered")
            return True
        logger.warning("Telegram refused the notification: HTTP %s", response.status_code)
        return False


@lru_cache
def get_notifier() -> Notifier:
    if notification_settings.telegram_enabled:
        return TelegramNotifier(notification_settings)
    return DisabledNotifier()


def render(event: NotificationEvent, **params: object) -> str:
    return MESSAGES[event].format(**params)


async def notify(notifier: Notifier, event: NotificationEvent, **params: object) -> bool:
    """Send an event. Any error is logged and swallowed, the caller has already done its work."""
    try:
        return await notifier.send(render(event, **params))
    except Exception:
        logger.exception("Notification %s could not be sent", event)
        return False
