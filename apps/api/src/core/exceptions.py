# SPDX-License-Identifier: AGPL-3.0-or-later
import logging
from collections.abc import Mapping
from http import HTTPStatus
from typing import Any

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field
from starlette.exceptions import HTTPException

logger = logging.getLogger(__name__)


class FieldError(BaseModel):
    field: str = Field(examples=["body.name"])
    message: str = Field(examples=["Field required"])


class ErrorResponse(BaseModel):
    """Single error format of the whole API."""

    code: str = Field(description="Stable machine-readable code", examples=["not_found"])
    message: str = Field(description="Human-readable text", examples=["Resource not found"])
    fields: list[FieldError] | None = Field(
        default=None, description="Invalid fields, only for validation errors"
    )


class AppError(Exception):
    """Base class of domain errors. Features subclass it in their own exceptions.py."""

    status_code: int = HTTPStatus.BAD_REQUEST
    code: str = "bad_request"
    message: str = "Bad request"
    headers: Mapping[str, str] | None = None

    def __init__(self, message: str | None = None) -> None:
        self.message = message or type(self).message
        super().__init__(self.message)


class NotFoundError(AppError):
    status_code = HTTPStatus.NOT_FOUND
    code = "not_found"
    message = "Resource not found"


class ConflictError(AppError):
    status_code = HTTPStatus.CONFLICT
    code = "conflict"
    message = "The request conflicts with the current state"


class UnauthorizedError(AppError):
    status_code = HTTPStatus.UNAUTHORIZED
    code = "unauthorized"
    message = "Authentication required"


class ForbiddenError(AppError):
    status_code = HTTPStatus.FORBIDDEN
    code = "forbidden"
    message = "Not enough permissions"


class ServiceUnavailableError(AppError):
    status_code = HTTPStatus.SERVICE_UNAVAILABLE
    code = "service_unavailable"
    message = "Service is temporarily unavailable"


def error_responses(*errors: type[AppError]) -> dict[int | str, dict[str, Any]]:
    """Build the `responses` argument of an endpoint from the errors it can return."""
    grouped: dict[int | str, dict[str, Any]] = {}
    for error in errors:
        status = int(error.status_code)
        entry = grouped.setdefault(
            status,
            {
                "model": ErrorResponse,
                "description": "",
                "content": {"application/json": {"examples": {}}},
            },
        )
        entry["description"] = "; ".join(filter(None, [entry["description"], error.message]))
        entry["content"]["application/json"]["examples"][error.code] = {
            "value": {"code": error.code, "message": error.message}
        }
    return grouped


def _response(status: int, body: ErrorResponse, headers: Any = None) -> JSONResponse:
    return JSONResponse(body.model_dump(exclude_none=True), status_code=status, headers=headers)


async def _handle_app_error(request: Request, exc: AppError) -> JSONResponse:
    level = logging.ERROR if exc.status_code >= 500 else logging.INFO
    logger.log(level, "Request rejected", extra={"code": exc.code, "status": int(exc.status_code)})
    body = ErrorResponse(code=exc.code, message=exc.message)
    return _response(exc.status_code, body, exc.headers)


async def _handle_validation_error(request: Request, exc: RequestValidationError) -> JSONResponse:
    # **Important: the default handler echoes the input back, which can contain a password or seed
    fields = [
        FieldError(field=".".join(str(part) for part in error["loc"]), message=error["msg"])
        for error in exc.errors()
    ]
    body = ErrorResponse(code="validation_error", message="Invalid request", fields=fields)
    return _response(HTTPStatus.UNPROCESSABLE_ENTITY, body)


async def _handle_http_exception(request: Request, exc: HTTPException) -> JSONResponse:
    body = ErrorResponse(
        code=HTTPStatus(exc.status_code).name.lower(),
        message=str(exc.detail),
    )
    return _response(exc.status_code, body, exc.headers)


async def _handle_unexpected(request: Request, exc: Exception) -> JSONResponse:
    logger.critical("Unhandled error", exc_info=exc)
    body = ErrorResponse(code="internal_error", message="Internal server error")
    return _response(HTTPStatus.INTERNAL_SERVER_ERROR, body)


def register_exception_handlers(app: FastAPI) -> None:
    app.add_exception_handler(AppError, _handle_app_error)
    app.add_exception_handler(RequestValidationError, _handle_validation_error)
    app.add_exception_handler(HTTPException, _handle_http_exception)
    app.add_exception_handler(Exception, _handle_unexpected)
