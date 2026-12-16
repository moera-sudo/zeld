# SPDX-License-Identifier: AGPL-3.0-or-later
import logging

from fastapi import APIRouter
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError

from src.config import get_settings
from src.core.db import SessionDep
from src.core.exceptions import ServiceUnavailableError, error_responses
from src.features.health.schemas import HealthResponse

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/health", tags=["Health"])


@router.get(
    "",
    response_model=HealthResponse,
    summary="Check that the API is ready",
    description="Public probe. Runs a trivial database query and returns the Zcash network.",
    responses=error_responses(ServiceUnavailableError),
)
async def get_health(session: SessionDep) -> HealthResponse:
    try:
        await session.execute(text("SELECT 1"))
    except (SQLAlchemyError, OSError) as exc:
        logger.error("Database is unavailable", extra={"error": type(exc).__name__})
        raise ServiceUnavailableError("Database is unavailable") from exc
    return HealthResponse(status="ok", network=get_settings().zcash_network)
