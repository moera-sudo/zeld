# SPDX-License-Identifier: AGPL-3.0-or-later
# Base domain errors, the common error format and FastAPI exception handlers.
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
    """Describe possible errors for Swagger, errors with the same status are grouped."""
    responses: dict[int | str, dict[str, Any]] = {}
    for error in errors:
        example = {"value": {"code": error.code, "message": error.message}}
        if error.status_code not in responses:
            responses[error.status_code] = {
                "model": ErrorResponse,
                "description": error.message,
                "content": {"application/json": {"examples": {error.code: example}}},
            }
        else:
            response = responses[error.status_code]
            response["description"] += f"; {error.message}"
            response["content"]["application/json"]["examples"][error.code] = example
    return responses


def build_error_response(
    status_code: int,
    code: str,
    message: str,
    fields: list[FieldError] | None = None,
    headers: Mapping[str, str] | None = None,
) -> JSONResponse:
    body = ErrorResponse(code=code, message=message, fields=fields)
    return JSONResponse(body.model_dump(exclude_none=True), status_code, headers)


async def handle_app_error(request: Request, exc: AppError) -> JSONResponse:
    level = logging.ERROR if exc.status_code >= 500 else logging.INFO
    logger.log(level, "Request rejected", extra={"code": exc.code, "status": int(exc.status_code)})
    return build_error_response(exc.status_code, exc.code, exc.message, headers=exc.headers)


async def handle_validation_error(request: Request, exc: RequestValidationError) -> JSONResponse:
    # **Important: the default handler returns the input, which can contain a password or seed
    fields = [
        FieldError(field=".".join(str(part) for part in error["loc"]), message=error["msg"])
        for error in exc.errors()
    ]
    return build_error_response(422, "validation_error", "Invalid request", fields=fields)


async def handle_http_exception(request: Request, exc: HTTPException) -> JSONResponse:
    code = HTTPStatus(exc.status_code).name.lower()
    return build_error_response(exc.status_code, code, str(exc.detail), headers=exc.headers)


async def handle_unexpected_error(request: Request, exc: Exception) -> JSONResponse:
    logger.critical("Unhandled error", exc_info=exc)
    return build_error_response(500, "internal_error", "Internal server error")


def register_exception_handlers(app: FastAPI) -> None:
    app.add_exception_handler(AppError, handle_app_error)
    app.add_exception_handler(RequestValidationError, handle_validation_error)
    app.add_exception_handler(HTTPException, handle_http_exception)
    app.add_exception_handler(Exception, handle_unexpected_error)
