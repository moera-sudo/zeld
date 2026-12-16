# SPDX-License-Identifier: AGPL-3.0-or-later
from src.core.db import SessionDep
from src.features.auth.dependencies import (
    AccountantDep,
    Auth,
    AuthDep,
    CurrentCompanyDep,
    CurrentUserDep,
    EmployeeDep,
    RecentPasswordDep,
    get_current_company,
    get_current_user,
    require_accountant,
    require_employee,
    require_recent_password,
)
from src.wallet.dependencies import WalletDep

__all__ = [
    "AccountantDep",
    "Auth",
    "AuthDep",
    "CurrentCompanyDep",
    "CurrentUserDep",
    "EmployeeDep",
    "RecentPasswordDep",
    "SessionDep",
    "WalletDep",
    "get_current_company",
    "get_current_user",
    "require_accountant",
    "require_employee",
    "require_recent_password",
]
