# SPDX-License-Identifier: AGPL-3.0-or-later
import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from typing import TypedDict

from fastapi import FastAPI
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

# Mapped classes refer to each other by table name, so all of them must be imported
import src.models  # noqa: F401
from src.config import get_settings
from src.core.db import create_engine, create_session_factory
from src.core.encryption import get_cipher
from src.core.exceptions import register_exception_handlers
from src.core.logging import configure_logging
from src.router import api_router
from src.wallet.client import WalletClient
from src.wallet.factory import open_wallet_client

logger = logging.getLogger(__name__)


class AppState(TypedDict):
    session_factory: async_sessionmaker[AsyncSession]
    wallet: WalletClient


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[AppState]:
    settings = get_settings()
    # Fail at startup, not on the first write, when an encryption key is malformed
    get_cipher()
    engine = create_engine(settings)
    logger.info(
        "API started",
        extra={"environment": settings.environment.value, "network": settings.zcash_network},
    )
    try:
        async with open_wallet_client(settings) as wallet:
            yield {"session_factory": create_session_factory(engine), "wallet": wallet}
    finally:
        await engine.dispose()
        logger.info("API stopped")


def create_app() -> FastAPI:
    configure_logging(get_settings().log_level)
    app = FastAPI(
        title="Zeld API",
        summary="Private salary payouts in Zcash",
        version="0.1.0",
        lifespan=lifespan,
        docs_url="/api/docs",
        redoc_url=None,
        openapi_url="/api/openapi.json",
    )
    app.include_router(api_router)
    register_exception_handlers(app)
    return app


app = create_app()
