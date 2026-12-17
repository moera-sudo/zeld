# SPDX-License-Identifier: AGPL-3.0-or-later
# Collects the routers of all features under the common /api prefix.
from fastapi import APIRouter

from src.config.settings import WalletBackend, get_settings
from src.features.account.router import router as account_router
from src.features.auth.router import router as auth_router
from src.features.dev_wallet.router import router as dev_wallet_router
from src.features.employee.router import router as employee_router
from src.features.health.router import router as health_router
from src.features.invites.router import router as invites_router
from src.features.journal.router import router as journal_router
from src.features.payouts.router import router as payouts_router
from src.features.payroll.period_router import router as payroll_period_router
from src.features.payroll.router import router as payroll_router
from src.features.setup.router import router as setup_router
from src.features.setup.router import settings_router
from src.features.team.router import router as team_router

router = APIRouter(prefix="/api")
router.include_router(health_router)
router.include_router(setup_router)
router.include_router(auth_router)
router.include_router(settings_router)
router.include_router(account_router)
router.include_router(team_router)
router.include_router(invites_router)
router.include_router(payroll_router)
router.include_router(payroll_period_router)
router.include_router(payouts_router)
router.include_router(journal_router)
router.include_router(employee_router)

if get_settings().wallet_backend is WalletBackend.MOCK:
    router.include_router(dev_wallet_router)
