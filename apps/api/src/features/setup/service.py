# SPDX-License-Identifier: AGPL-3.0-or-later
# First-run wizard and company settings.
import logging
from datetime import UTC, datetime

from pydantic import SecretStr
from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from src.config.settings import get_settings
from src.features.auth import service as auth_service
from src.features.auth.constants import Role
from src.features.auth.models import CompanyMember
from src.features.auth.service import CurrentAuth
from src.features.auth.utils import TokenPair
from src.features.journal import service as journal_service
from src.features.setup.constants import SetupStep
from src.features.setup.exceptions import (
    InsecureUrlError,
    SamePasswordError,
    SetupCompletedError,
    WrongSetupCodeError,
    WrongSetupStepError,
)
from src.features.setup.models import SetupCode
from src.features.setup.schemas import (
    CompanySettingsRequest,
    CreateCompanyRequest,
    ImportWalletRequest,
    UpdateSettingsRequest,
)
from src.features.setup.utils import generate_setup_code, normalize_setup_code
from src.features.team.models import Company
from src.utils.security import hash_token, verify_password, verify_token
from src.wallet.client import WalletClient
from src.wallet.schemas import CreatedWallet

logger = logging.getLogger(__name__)


async def issue_setup_code(db: AsyncSession) -> str | None:
    """Replace the setup code. Returns None when the company already exists."""
    if await db.scalar(select(Company.id).limit(1)):
        return None
    code = generate_setup_code()
    values = {"code_hash": hash_token(normalize_setup_code(code)), "created_at": datetime.now(UTC)}
    await db.execute(
        insert(SetupCode)
        .values(id=1, **values)
        .on_conflict_do_update(index_elements=[SetupCode.id], set_=values)
    )
    await db.commit()
    return code


async def get_current_step(db: AsyncSession, wallet: WalletClient) -> SetupStep:
    company = await db.scalar(select(Company).limit(1))
    if company is None:
        return SetupStep.COMPANY
    if company.setup_completed_at:
        return SetupStep.COMPLETED
    # The wallet itself is asked, so a lost answer or a restart cannot break the wizard
    wallet_status = await wallet.get_status()
    if not wallet_status.initialized:
        return SetupStep.WALLET
    if not wallet_status.seed_confirmed:
        return SetupStep.SEED_CONFIRMATION
    return SetupStep.SETTINGS


async def create_company(db: AsyncSession, data: CreateCompanyRequest) -> TokenPair:
    # The row lock lets only one of two simultaneous requests pass
    setup_code = await db.scalar(select(SetupCode).with_for_update())
    if setup_code is None:
        raise SetupCompletedError
    typed_code = normalize_setup_code(data.setup_code.get_secret_value())
    if not verify_token(typed_code, setup_code.code_hash):
        logger.warning("Wrong setup code")
        raise WrongSetupCodeError

    company = Company(name=data.company_name, currency=data.currency, timezone=data.timezone)
    db.add(company)
    user = await auth_service.create_user(db, data.login, data.password)
    db.add(CompanyMember(company_id=company.id, user_id=user.id, role=Role.ACCOUNTANT))
    await db.delete(setup_code)
    journal_service.add_entry(db, company.id, "company.created", user_id=user.id)
    tokens = await auth_service.create_login_session(db, user)
    await db.commit()
    return tokens


async def create_wallet(
    db: AsyncSession, wallet: WalletClient, auth: CurrentAuth, password: SecretStr
) -> CreatedWallet:
    """Until the seed phrase is confirmed, a repeated call replaces the wallet."""
    await _lock_company_on_step(db, wallet, auth, SetupStep.WALLET, SetupStep.SEED_CONFIRMATION)
    await _check_wallet_password_differs(auth, password)
    created = await wallet.create_wallet(password)
    journal_service.add_entry(db, auth.company.id, "wallet.created", user_id=auth.user.id)
    await db.commit()
    return created


async def import_wallet(
    db: AsyncSession, wallet: WalletClient, auth: CurrentAuth, data: ImportWalletRequest
) -> None:
    await _lock_company_on_step(db, wallet, auth, SetupStep.WALLET, SetupStep.SEED_CONFIRMATION)
    await _check_wallet_password_differs(auth, data.password)
    words = data.seed_phrase.get_secret_value().lower().split()
    await wallet.import_wallet(SecretStr(" ".join(words)), data.password, data.birthday_height)
    journal_service.add_entry(db, auth.company.id, "wallet.imported", user_id=auth.user.id)
    await db.commit()


async def confirm_seed(
    db: AsyncSession, wallet: WalletClient, auth: CurrentAuth, words: dict[int, SecretStr]
) -> None:
    await _lock_company_on_step(db, wallet, auth, SetupStep.SEED_CONFIRMATION)
    normalized = {
        position: SecretStr(word.get_secret_value().strip().lower())
        for position, word in words.items()
    }
    await wallet.confirm_seed(normalized)
    journal_service.add_entry(db, auth.company.id, "wallet.seed_confirmed", user_id=auth.user.id)
    await db.commit()


async def complete_setup(
    db: AsyncSession, wallet: WalletClient, auth: CurrentAuth, data: CompanySettingsRequest
) -> Company:
    company = await _lock_company_on_step(db, wallet, auth, SetupStep.SETTINGS)
    _check_https(data.public_url)
    wallet_status = await wallet.get_status()
    company.wallet_account_id = wallet_status.account_id
    company.public_url = data.public_url
    company.payout_day = data.payout_day
    company.setup_completed_at = datetime.now(UTC)
    journal_service.add_entry(db, company.id, "setup.completed", user_id=auth.user.id)
    await db.commit()
    return company


async def update_settings(
    db: AsyncSession, auth: CurrentAuth, data: UpdateSettingsRequest
) -> Company:
    """Only the passed fields are changed."""
    company = auth.company
    changes = data.model_dump(exclude_none=True)
    if not changes:
        return company
    if data.public_url:
        _check_https(data.public_url)
    if "company_name" in changes:
        changes["name"] = changes.pop("company_name")
    for field, value in changes.items():
        setattr(company, field, value)
    journal_service.add_entry(
        db,
        company.id,
        "settings.updated",
        user_id=auth.user.id,
        details={"fields": sorted(changes)},
    )
    await db.commit()
    return company


async def _lock_company_on_step(
    db: AsyncSession, wallet: WalletClient, auth: CurrentAuth, *allowed_steps: SetupStep
) -> Company:
    """Check that the wizard is on one of the steps. The lock stops simultaneous requests."""
    result = await db.scalars(
        select(Company)
        .where(Company.id == auth.company.id)
        .with_for_update()
        # The company is already loaded, read it again under the lock
        .execution_options(populate_existing=True)
    )
    company = result.one()
    step = await get_current_step(db, wallet)
    if step is SetupStep.COMPLETED:
        raise SetupCompletedError
    if step not in allowed_steps:
        raise WrongSetupStepError
    return company


async def _check_wallet_password_differs(auth: CurrentAuth, wallet_password: SecretStr) -> None:
    # A stolen login password must not open the wallet
    if await verify_password(wallet_password, auth.user.password_hash):
        raise SamePasswordError


def _check_https(url: str) -> None:
    if get_settings().is_production and not url.startswith("https://"):
        raise InsecureUrlError
