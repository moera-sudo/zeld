# SPDX-License-Identifier: AGPL-3.0-or-later
from src.core.exceptions import ConflictError


class AccountNotReadyError(ConflictError):
    code = "account_not_ready"
    message = "Finish the setup first"
