# SPDX-License-Identifier: AGPL-3.0-or-later
from src.config.database import Base
from src.features.auth.models import CompanyMember, LoginThrottle, RefreshSession, User
from src.features.bonuses.models import Bonus
from src.features.documents.models import CompanySigningKey, IncomeCertificate
from src.features.invites.models import Invite
from src.features.journal.models import JournalEntry
from src.features.payouts.models import Payout
from src.features.payroll.models import PayrollPeriod, PayrollPeriodRate, SalarySetting
from src.features.setup.models import SetupCode
from src.features.team.models import Company, Employee, EmployeeAddress
from src.features.zns.models import ZnsBinding

# Every feature model must be listed here, Alembic reads the metadata from this module
__all__ = [
    "Base",
    "Bonus",
    "Company",
    "CompanyMember",
    "CompanySigningKey",
    "Employee",
    "EmployeeAddress",
    "IncomeCertificate",
    "Invite",
    "JournalEntry",
    "LoginThrottle",
    "Payout",
    "PayrollPeriod",
    "PayrollPeriodRate",
    "RefreshSession",
    "SalarySetting",
    "SetupCode",
    "User",
    "ZnsBinding",
]
