# SPDX-License-Identifier: AGPL-3.0-or-later
from enum import StrEnum


class InvitePurpose(StrEnum):
    REGISTRATION = "registration"
    PASSWORD_RESET = "password_reset"  # noqa: S105
