# SPDX-License-Identifier: AGPL-3.0-or-later
# Entry point of the Zeld API.
import asyncio
import contextlib
import logging
from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

# Models refer to each other by table name, so all of them must be imported
import src.models  # noqa: F401
from src.config.database import AsyncSessionLocal, engine
from src.config.logging import setup_logging
from src.config.settings import get_settings
from src.exceptions import register_exception_handlers
from src.features.scheduler import service as scheduler_service
from src.features.scheduler.config import scheduler_settings
from src.features.setup.service import issue_setup_code
from src.router import router
from src.utils.encryption import get_cipher
from src.wallet.client import WalletClient
from src.wallet.factory import open_wallet_client

setup_logging()
logger = logging.getLogger(__name__)
settings = get_settings()


async def show_setup_code() -> None:
    """Print the code for the setup wizard, only while there is no company yet."""
    async with AsyncSessionLocal() as db:
        setup_code = await issue_setup_code(db)
    if setup_code:
        logger.warning("Zeld is not set up yet. One-time setup code: %s", setup_code)


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[dict[str, WalletClient]]:
    logger.info("Starting Zeld API: %s, %s", settings.environment, settings.zcash_network)
    # A malformed encryption key must fail here and not on the first write
    get_cipher()
    try:
        await show_setup_code()
        async with open_wallet_client(settings) as wallet:
            scheduler = None
            if scheduler_settings.scheduler_enabled:
                scheduler = asyncio.create_task(scheduler_service.run_forever(wallet))
            try:
                # Available in every request as request.state.wallet, see get_wallet
                yield {"wallet": wallet}
            finally:
                if scheduler is not None:
                    scheduler.cancel()
                    with contextlib.suppress(asyncio.CancelledError):
                        await scheduler
    finally:
        await engine.dispose()
        logger.info("Zeld API stopped")


app = FastAPI(
    title="Zeld API",
    summary="Private salary payouts in Zcash",
    version="0.4.1",
    docs_url="/api/docs",
    redoc_url=None,
    openapi_url="/api/openapi.json",
    lifespan=lifespan,
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    # The refresh token is sent in a cookie
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
    expose_headers=["Retry-After"],
)
register_exception_handlers(app)
app.include_router(router)
