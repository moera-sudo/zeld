# SPDX-License-Identifier: AGPL-3.0-or-later
from http import HTTPStatus

from src.exceptions import AppError, NotFoundError, ServiceUnavailableError


class ZnsNameNotFoundError(NotFoundError):
    code = "zns_name_not_found"
    message = "The ZNS name is not registered or has no address"


class ZnsBindingNotFoundError(NotFoundError):
    code = "zns_binding_not_found"
    message = "No ZNS name is linked"


class InvalidZnsNameError(AppError):
    status_code = HTTPStatus.UNPROCESSABLE_ENTITY
    code = "invalid_zns_name"
    message = "This is not a valid ZNS name"


class ZnsUnavailableError(ServiceUnavailableError):
    code = "zns_unavailable"
    message = "The ZNS indexer cannot be reached, try again later"
