# SPDX-License-Identifier: AGPL-3.0-or-later
# First-run wizard (/setup) and company settings (/settings).
from fastapi import APIRouter, Depends, Response, status
from sqlalchemy.ext.asyncio import AsyncSession

from src.config.database import get_db
from src.config.settings import get_settings
from src.dependencies import get_wallet, require_accountant
from src.exceptions import UnauthorizedError, error_responses, private_validation
from src.features.auth.exceptions import AccountantOnlyError
from src.features.auth.schemas import TokenResponse
from src.features.auth.service import CurrentAuth
from src.features.auth.utils import build_token_response
from src.features.setup import service as setup_service
from src.features.setup.exceptions import (
    InsecureUrlError,
    SamePasswordError,
    SetupCompletedError,
    WrongSetupCodeError,
    WrongSetupStepError,
)
from src.features.setup.schemas import (
    CheckUrlRequest,
    CheckUrlResponse,
    CompanySettingsRequest,
    CompanySettingsResponse,
    ConfirmSeedRequest,
    ConnectionStatusResponse,
    CreateCompanyRequest,
    CreateWalletRequest,
    CreateWalletResponse,
    ImportWalletRequest,
    SetupStatusResponse,
    UpdateSettingsRequest,
)
from src.features.setup.utils import is_local_url, probe_public_url
from src.features.team.models import Company
from src.wallet.client import WalletClient
from src.wallet.exceptions import InvalidSeedError, WalletUnavailableError, WrongSeedWordsError

router = APIRouter(prefix="/setup", tags=["Setup wizard"])
settings_router = APIRouter(prefix="/settings", tags=["Company settings"])

access_errors = (UnauthorizedError, AccountantOnlyError)
step_errors = (
    *access_errors,
    SetupCompletedError,
    WrongSetupStepError,
    WalletUnavailableError,
)


def build_settings_response(company: Company) -> CompanySettingsResponse:
    return CompanySettingsResponse(
        company_name=company.name,
        currency=company.currency,
        timezone=company.timezone,
        public_url=company.public_url,
        payout_day=company.payout_day,
    )


@router.get(
    "/status",
    response_model=SetupStatusResponse,
    summary="Get the current wizard step",
    description="Public. The interface opens the wizard until the step becomes `completed`.",
    responses=error_responses(WalletUnavailableError),
)
async def get_setup_status(
    db: AsyncSession = Depends(get_db), wallet: WalletClient = Depends(get_wallet)
) -> SetupStatusResponse:
    step = await setup_service.get_current_step(db, wallet)
    return SetupStatusResponse(step=step, network=get_settings().zcash_network)


@router.post(
    "/company",
    response_model=TokenResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Step 1: create the company and the accountant",
    description=(
        "Needs the one-time code from the server console, so nobody else in the network can take "
        "over a fresh installation. The accountant is signed in right away."
    ),
    responses=error_responses(WrongSetupCodeError, SetupCompletedError),
)
@private_validation(WrongSetupCodeError, "setup_code")
async def create_company(
    payload: CreateCompanyRequest, response: Response, db: AsyncSession = Depends(get_db)
) -> TokenResponse:
    tokens = await setup_service.create_company(db, payload)
    return build_token_response(response, tokens)


@router.get(
    "/connection",
    response_model=ConnectionStatusResponse,
    summary="Check the connection to the Zcash network",
    description="Live state of the wallet service and its lightwalletd server.",
    responses=error_responses(*access_errors, WalletUnavailableError),
)
async def get_connection(
    auth: CurrentAuth = Depends(require_accountant), wallet: WalletClient = Depends(get_wallet)
) -> ConnectionStatusResponse:
    wallet_status = await wallet.get_status()
    return ConnectionStatusResponse(
        connected=wallet_status.connected,
        network=wallet_status.network,
        synced=wallet_status.synced,
        chain_height=wallet_status.chain_height,
        scanned_height=wallet_status.scanned_height,
    )


@router.post(
    "/wallet",
    response_model=CreateWalletResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Step 2: create the company wallet",
    description=(
        "Returns the seed phrase once. Until it is confirmed, the call can be repeated and gives "
        "a new wallet: the previous one never had an address, so no money can be lost."
    ),
    responses=error_responses(*step_errors, SamePasswordError),
)
async def create_wallet(
    payload: CreateWalletRequest,
    response: Response,
    auth: CurrentAuth = Depends(require_accountant),
    db: AsyncSession = Depends(get_db),
    wallet: WalletClient = Depends(get_wallet),
) -> CreateWalletResponse:
    created = await setup_service.create_wallet(db, wallet, auth, payload.password)
    # **Important: the seed phrase must not stay in any browser or proxy cache
    response.headers["Cache-Control"] = "no-store"
    return CreateWalletResponse(
        seed_phrase=created.seed_phrase.get_secret_value().split(),
        birthday_height=created.birthday_height,
    )


@router.post(
    "/wallet/confirm",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Step 3: confirm the seed phrase",
    description="Checks at least three words, so the accountant really has a written copy.",
    responses=error_responses(*step_errors, WrongSeedWordsError),
)
async def confirm_seed(
    payload: ConfirmSeedRequest,
    auth: CurrentAuth = Depends(require_accountant),
    db: AsyncSession = Depends(get_db),
    wallet: WalletClient = Depends(get_wallet),
) -> None:
    await setup_service.confirm_seed(db, wallet, auth, payload.words)


@router.post(
    "/wallet/import",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Steps 2 and 3: restore an existing wallet",
    description="Replaces creation and confirmation. Only testnet wallets are supported.",
    responses=error_responses(*step_errors, SamePasswordError, InvalidSeedError),
)
async def import_wallet(
    payload: ImportWalletRequest,
    auth: CurrentAuth = Depends(require_accountant),
    db: AsyncSession = Depends(get_db),
    wallet: WalletClient = Depends(get_wallet),
) -> None:
    await setup_service.import_wallet(db, wallet, auth, payload)


@router.post(
    "/complete",
    response_model=CompanySettingsResponse,
    summary="Step 4: save the settings and finish",
    description="After this call the wizard is closed forever.",
    responses=error_responses(*step_errors, InsecureUrlError),
)
async def complete_setup(
    payload: CompanySettingsRequest,
    auth: CurrentAuth = Depends(require_accountant),
    db: AsyncSession = Depends(get_db),
    wallet: WalletClient = Depends(get_wallet),
) -> CompanySettingsResponse:
    company = await setup_service.complete_setup(db, wallet, auth, payload)
    return build_settings_response(company)


@settings_router.get(
    "",
    response_model=CompanySettingsResponse,
    summary="Get company settings",
    description="Accountant only.",
    responses=error_responses(*access_errors),
)
async def get_company_settings(
    auth: CurrentAuth = Depends(require_accountant),
) -> CompanySettingsResponse:
    return build_settings_response(auth.company)


@settings_router.patch(
    "",
    response_model=CompanySettingsResponse,
    summary="Change company settings",
    description="Missing fields stay unchanged. The currency is fixed after the setup.",
    responses=error_responses(*access_errors, InsecureUrlError),
)
async def update_company_settings(
    payload: UpdateSettingsRequest,
    auth: CurrentAuth = Depends(require_accountant),
    db: AsyncSession = Depends(get_db),
) -> CompanySettingsResponse:
    company = await setup_service.update_settings(db, auth, payload)
    return build_settings_response(company)


@settings_router.post(
    "/check-url",
    response_model=CheckUrlResponse,
    summary="Check the public address",
    description=(
        "The server opens its own address. A negative answer is a warning and not a ban: a server "
        "behind some routers cannot see itself although employees can. Nothing is saved."
    ),
    responses=error_responses(*access_errors),
)
async def check_url(
    payload: CheckUrlRequest, auth: CurrentAuth = Depends(require_accountant)
) -> CheckUrlResponse:
    problem = await probe_public_url(payload.public_url)
    return CheckUrlResponse(
        public_url=payload.public_url,
        reachable=problem is None,
        problem=problem,
        https=payload.public_url.startswith("https://"),
        local_only=is_local_url(payload.public_url),
    )
