# SPDX-License-Identifier: AGPL-3.0-or-later
# Telegram notifications of the accountant: state and a test message.
from fastapi import APIRouter, Depends

from src.dependencies import require_accountant
from src.exceptions import UnauthorizedError, error_responses
from src.features.auth.exceptions import AccountantOnlyError
from src.features.auth.service import CurrentAuth
from src.features.notifications import service as notifications_service
from src.features.notifications.constants import NotificationEvent
from src.features.notifications.schemas import NotificationStatus, TestNotificationResult
from src.features.notifications.service import Notifier, get_notifier

router = APIRouter(prefix="/notifications", tags=["Notifications"])
access_errors = (UnauthorizedError, AccountantOnlyError)


@router.get(
    "",
    response_model=NotificationStatus,
    summary="Are Telegram notifications on",
    description=(
        "Accountant only. Notifications are configured in .env by the administrator. They tell "
        "about approved, paid and paused periods and ZNS changes, never amounts or addresses."
    ),
    responses=error_responses(*access_errors),
)
async def get_status(
    auth: CurrentAuth = Depends(require_accountant),
    notifier: Notifier = Depends(get_notifier),
) -> NotificationStatus:
    return NotificationStatus(configured=notifier.configured)


@router.post(
    "/test",
    response_model=TestNotificationResult,
    summary="Send a test notification",
    description="Accountant only. A failed delivery is reported in `delivered`, not as an error.",
    responses=error_responses(*access_errors),
)
async def send_test(
    auth: CurrentAuth = Depends(require_accountant),
    notifier: Notifier = Depends(get_notifier),
) -> TestNotificationResult:
    delivered = await notifications_service.notify(notifier, NotificationEvent.TEST)
    return TestNotificationResult(configured=notifier.configured, delivered=delivered)
