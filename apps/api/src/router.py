# SPDX-License-Identifier: AGPL-3.0-or-later
from fastapi import APIRouter

from src.features.health.router import router as health_router

api_router = APIRouter(prefix="/api")
api_router.include_router(health_router)
