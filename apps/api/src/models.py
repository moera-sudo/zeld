# SPDX-License-Identifier: AGPL-3.0-or-later
from src.config.database import Base
from src.features.auth.models import CompanyMember, LoginThrottle, RefreshSession, User
from src.features.journal.models import JournalEntry
from src.features.payroll.models import SalarySetting
from src.features.setup.models import SetupCode
from src.features.team.models import Company, Employee

# Every feature model must be listed here, Alembic reads the metadata from this module
__all__ = [
    "Base",
    "Company",
    "CompanyMember",
    "Employee",
    "JournalEntry",
    "LoginThrottle",
    "RefreshSession",
    "SalarySetting",
    "SetupCode",
    "User",
]
