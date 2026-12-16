# SPDX-License-Identifier: AGPL-3.0-or-later
from http import HTTPStatus

from src.exceptions import AppError, ConflictError


class InvalidInviteError(AppError):
    # One error for every reason, a stranger must not learn whether the link has ever existed
    status_code = HTTPStatus.GONE
    code = "invalid_invite"
    message = "The link is wrong, already used or expired, ask the accountant for a new one"


class PublicUrlMissingError(ConflictError):
    code = "public_url_missing"
    message = "Finish the setup first, the public address is not set"
