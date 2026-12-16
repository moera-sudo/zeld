# SPDX-License-Identifier: AGPL-3.0-or-later
from fastapi import APIRouter

from src.config import WalletBackend, get_settings
from src.features.dev_wallet.router import router as dev_wallet_router
from src.features.health.router import router as health_router

api_router = APIRouter(prefix="/api")
api_router.include_router(health_router)

if get_settings().wallet_backend is WalletBackend.MOCK:
    api_router.include_router(dev_wallet_router)
