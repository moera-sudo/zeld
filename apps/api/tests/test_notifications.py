# SPDX-License-Identifier: AGPL-3.0-or-later
import json
import logging

import httpx
import pytest
from httpx import AsyncClient
from pydantic import SecretStr
from sqlalchemy.ext.asyncio import AsyncSession

from src.features.notifications import service as notifications_service
from src.features.notifications.config import NotificationSettings
from src.features.notifications.constants import MESSAGES, NotificationEvent
from src.features.notifications.service import TelegramNotifier
from src.features.team.models import Company
from tests.payroll_helpers import (
    FixedRates,
    RecordingNotifier,
    add_paid_employee,
    as_employee,
    pay_period,
)

TOKEN = "123456:secret-bot-token"


async def test_notifications_are_off_by_default(accountant: AsyncClient) -> None:
    assert (await accountant.get("/api/notifications")).json() == {"configured": False}
    result = await accountant.post("/api/notifications/test")
    assert result.json() == {"configured": False, "delivered": False}


async def test_payroll_events_without_private_data(
    accountant: AsyncClient,
    session: AsyncSession,
    company: Company,
    rates: FixedRates,
    notifier: RecordingNotifier,
) -> None:
    alice = await add_paid_employee(session, company, "alice")
    await pay_period(accountant, "2026-11-01", "2026-11-30")
    assert (
        notifier.messages[0] == "Zeld: payroll period 2026-11-01..2026-11-30 approved, 1 payouts."
    )
    assert notifier.messages[-1] == "Zeld: payroll period 2026-11-01..2026-11-30 is fully paid."
    texts = " ".join(notifier.messages)
    for secret in (alice.address, "Person alice", "100", "20000000", "0.2"):
        assert secret not in texts

    await as_employee(accountant, alice)
    assert (await accountant.post("/api/notifications/test")).status_code == 403


def test_every_event_has_a_message() -> None:
    assert set(MESSAGES) == set(NotificationEvent)


async def test_telegram_delivery(caplog: pytest.LogCaptureFixture) -> None:
    caplog.set_level(logging.DEBUG)
    requests: list[httpx.Request] = []
    status = {"code": 200}

    def handler(request: httpx.Request) -> httpx.Response:
        requests.append(request)
        return httpx.Response(status["code"], json={"ok": status["code"] == 200})

    settings = NotificationSettings(telegram_bot_token=SecretStr(TOKEN), telegram_chat_id="-100500")
    assert settings.telegram_enabled
    notifier = TelegramNotifier(settings, transport=httpx.MockTransport(handler))
    assert await notifier.send("hello") is True
    assert str(requests[0].url) == f"https://api.telegram.org/bot{TOKEN}/sendMessage"
    assert json.loads(requests[0].content) == {"chat_id": "-100500", "text": "hello"}

    status["code"] = 401
    assert await notifier.send("hello") is False

    def refuse(request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError(f"cannot reach {request.url}")

    offline = TelegramNotifier(settings, transport=httpx.MockTransport(refuse))
    assert await offline.send("hello") is False
    assert TOKEN not in caplog.text


async def test_a_broken_notifier_never_breaks_the_caller() -> None:
    class Broken:
        configured = True

        async def send(self, text: str) -> bool:
            raise RuntimeError("boom")

    assert await notifications_service.notify(Broken(), NotificationEvent.TEST) is False
    assert not NotificationSettings(telegram_chat_id="1").telegram_enabled
