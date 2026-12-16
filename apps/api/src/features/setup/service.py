# SPDX-License-Identifier: AGPL-3.0-or-later
import logging
from datetime import UTC, datetime

from pydantic import SecretStr
from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from src.config import Environment, get_settings
from src.core.security import hash_token, tokens_match, verify_password
from src.features.auth import service as auth_service
from src.features.auth.constants import Role
from src.features.auth.dependencies import Auth
from src.features.auth.models import CompanyMember
from src.features.auth.service import IssuedTokens
from src.features.journal import service as journal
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
    UpdateSettingsRequest,
)
from src.features.setup.utils import generate_setup_code, normalize_setup_code
from src.features.team.models import Company
from src.wallet.client import WalletClient
from src.wallet.schemas import CreatedWallet

logger = logging.getLogger(__name__)


async def issue_setup_code(session: AsyncSession) -> str | None:
    """Replace the setup code. Returns None when the company already exists."""
    if await session.scalar(select(Company.id).limit(1)):
        return None
    code = generate_setup_code()
    values = {"code_hash": hash_token(normalize_setup_code(code)), "created_at": datetime.now(UTC)}
    await session.execute(
        insert(SetupCode)
        .values(id=1, **values)
        .on_conflict_do_update(index_elements=[SetupCode.id], set_=values)
    )
    await session.commit()
    return code


async def get_step(session: AsyncSession, wallet: WalletClient) -> SetupStep:
    company = await session.scalar(select(Company).limit(1))
    if company is None:
        return SetupStep.COMPANY
    if company.setup_completed_at:
        return SetupStep.COMPLETED
    # The wallet is the source of truth, so a lost answer or a restart cannot break the wizard
    status = await wallet.get_status()
    if not status.initialized:
        return SetupStep.WALLET
    return SetupStep.SETTINGS if status.seed_confirmed else SetupStep.SEED_CONFIRMATION


async def create_company(session: AsyncSession, data: CreateCompanyRequest) -> IssuedTokens:
    # The row lock lets only one of two simultaneous requests pass
    setup_code = await session.scalar(select(SetupCode).with_for_update())
    if setup_code is None:
        raise SetupCompletedError
    if not tokens_match(
        normalize_setup_code(data.setup_code.get_secret_value()), setup_code.code_hash
    ):
        logger.warning("Wrong setup code")
        raise WrongSetupCodeError

    company = Company(name=data.company_name, currency=data.currency, timezone=data.timezone)
    session.add(company)
    user = await auth_service.create_user(session, data.login, data.password)
    session.add(CompanyMember(company_id=company.id, user_id=user.id, role=Role.ACCOUNTANT))
    await session.delete(setup_code)
    journal.record(
        session,
        company_id=company.id,
        actor_user_id=user.id,
        action="company.created",
        entity="company",
        entity_id=company.id,
    )
    tokens = await auth_service.open_session(session, user)
    await session.commit()
    return tokens


async def create_wallet(
    session: AsyncSession, wallet: WalletClient, auth: Auth, password: SecretStr
) -> CreatedWallet:
    """Create the wallet, or replace it while its seed phrase is not confirmed."""
    await _lock_step(session, wallet, auth, SetupStep.WALLET, SetupStep.SEED_CONFIRMATION)
    await _require_other_password(auth, password)
    created = await wallet.create_wallet(password)
    _record(session, auth, "wallet.created")
    await session.commit()
    return created


async def import_wallet(
    session: AsyncSession,
    wallet: WalletClient,
    auth: Auth,
    seed_phrase: SecretStr,
    password: SecretStr,
    birthday_height: int | None,
) -> None:
    await _lock_step(session, wallet, auth, SetupStep.WALLET, SetupStep.SEED_CONFIRMATION)
    await _require_other_password(auth, password)
    normalized = SecretStr(" ".join(seed_phrase.get_secret_value().lower().split()))
    await wallet.import_wallet(normalized, password, birthday_height)
    _record(session, auth, "wallet.imported")
    await session.commit()


async def confirm_seed(
    session: AsyncSession, wallet: WalletClient, auth: Auth, words: dict[int, SecretStr]
) -> None:
    await _lock_step(session, wallet, auth, SetupStep.SEED_CONFIRMATION)
    normalized = {
        position: SecretStr(word.get_secret_value().strip().lower())
        for position, word in words.items()
    }
    await wallet.confirm_seed(normalized)
    _record(session, auth, "wallet.seed_confirmed")
    await session.commit()


async def complete(
    session: AsyncSession, wallet: WalletClient, auth: Auth, data: CompanySettingsRequest
) -> Company:
    company = await _lock_step(session, wallet, auth, SetupStep.SETTINGS)
    _check_public_url(data.public_url)
    company.wallet_account_id = (await wallet.get_status()).account_id
    company.public_url = data.public_url
    company.payout_day = data.payout_day
    company.setup_completed_at = datetime.now(UTC)
    _record(session, auth, "setup.completed")
    await session.commit()
    return company


async def update_settings(
    session: AsyncSession, auth: Auth, data: UpdateSettingsRequest
) -> Company:
    changes = data.model_dump(exclude_none=True)
    if data.public_url:
        _check_public_url(data.public_url)
    if "company_name" in changes:
        changes["name"] = changes.pop("company_name")
    for field, value in changes.items():
        setattr(auth.company, field, value)
    if changes:
        _record(session, auth, "settings.updated", {"fields": sorted(changes)})
    await session.commit()
    return auth.company


def _check_public_url(url: str) -> None:
    production = get_settings().environment is Environment.PRODUCTION
    if production and not url.startswith("https://"):
        raise InsecureUrlError


async def _lock_step(
    session: AsyncSession, wallet: WalletClient, auth: Auth, *allowed: SetupStep
) -> Company:
    """Serialize the wizard and make sure that the requested step is the current one."""
    company = (
        await session.scalars(
            select(Company)
            .where(Company.id == auth.company.id)
            .with_for_update()
            .execution_options(populate_existing=True)
        )
    ).one()
    step = await get_step(session, wallet)
    if step is SetupStep.COMPLETED:
        raise SetupCompletedError
    if step not in allowed:
        raise WrongSetupStepError
    return company


async def _require_other_password(auth: Auth, password: SecretStr) -> None:
    # A stolen login password must not open the wallet
    if await verify_password(password, auth.user.password_hash):
        raise SamePasswordError


def _record(
    session: AsyncSession, auth: Auth, action: str, details: dict[str, object] | None = None
) -> None:
    journal.record(
        session,
        company_id=auth.company.id,
        actor_user_id=auth.user.id,
        action=action,
        entity="company",
        entity_id=auth.company.id,
        details=details,
    )
