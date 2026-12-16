# SPDX-License-Identifier: AGPL-3.0-or-later
from http import HTTPStatus

from fastapi import APIRouter, Response

from src.config import get_settings
from src.core.db import SessionDep
from src.core.exceptions import UnauthorizedError, error_responses
from src.features.auth.dependencies import AccountantDep
from src.features.auth.exceptions import AccountantOnlyError
from src.features.auth.router import token_response
from src.features.auth.schemas import TokenResponse
from src.features.setup import service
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
    is_local_url,
)
from src.features.setup.utils import probe_public_url
from src.features.team.models import Company
from src.wallet.dependencies import WalletDep
from src.wallet.exceptions import InvalidSeedError, WalletUnavailableError, WrongSeedWordsError

router = APIRouter(prefix="/setup", tags=["Setup wizard"])
settings_router = APIRouter(prefix="/settings", tags=["Company settings"])

_ACCESS_ERRORS = (UnauthorizedError, AccountantOnlyError)
_STEP_ERRORS = (
    *_ACCESS_ERRORS,
    SetupCompletedError,
    WrongSetupStepError,
    WalletUnavailableError,
)


def _settings_response(company: Company) -> CompanySettingsResponse:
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
async def get_setup_status(session: SessionDep, wallet: WalletDep) -> SetupStatusResponse:
    step = await service.get_step(session, wallet)
    return SetupStatusResponse(step=step, network=get_settings().zcash_network)


@router.post(
    "/company",
    response_model=TokenResponse,
    status_code=HTTPStatus.CREATED,
    summary="Step 1: create the company and the accountant",
    description=(
        "Needs the one-time code from the server console, so nobody else in the network can take "
        "over a fresh installation. The accountant is signed in right away."
    ),
    responses=error_responses(WrongSetupCodeError, SetupCompletedError),
)
async def create_company(
    body: CreateCompanyRequest, session: SessionDep, response: Response
) -> TokenResponse:
    return token_response(response, await service.create_company(session, body))


@router.get(
    "/connection",
    response_model=ConnectionStatusResponse,
    summary="Check the connection to the Zcash network",
    description="Live state of the wallet service and its lightwalletd server.",
    responses=error_responses(*_ACCESS_ERRORS, WalletUnavailableError),
)
async def get_connection(auth: AccountantDep, wallet: WalletDep) -> ConnectionStatusResponse:
    status = await wallet.get_status()
    return ConnectionStatusResponse(
        connected=status.connected,
        network=status.network,
        synced=status.synced,
        chain_height=status.chain_height,
        scanned_height=status.scanned_height,
    )


@router.post(
    "/wallet",
    response_model=CreateWalletResponse,
    status_code=HTTPStatus.CREATED,
    summary="Step 2: create the company wallet",
    description=(
        "Returns the seed phrase once. Until it is confirmed, the call can be repeated and gives "
        "a new wallet: the previous one never had an address, so no money can be lost."
    ),
    responses=error_responses(*_STEP_ERRORS, SamePasswordError),
)
async def create_wallet(
    body: CreateWalletRequest,
    auth: AccountantDep,
    session: SessionDep,
    wallet: WalletDep,
    response: Response,
) -> CreateWalletResponse:
    created = await service.create_wallet(session, wallet, auth, body.password)
    # **Important: the seed phrase must not stay in any browser or proxy cache
    response.headers["Cache-Control"] = "no-store"
    return CreateWalletResponse(
        seed_phrase=created.seed_phrase.get_secret_value().split(),
        birthday_height=created.birthday_height,
    )


@router.post(
    "/wallet/confirm",
    status_code=HTTPStatus.NO_CONTENT,
    summary="Step 3: confirm the seed phrase",
    description="Checks at least three words, so the accountant really has a written copy.",
    responses=error_responses(*_STEP_ERRORS, WrongSeedWordsError),
)
async def confirm_seed(
    body: ConfirmSeedRequest, auth: AccountantDep, session: SessionDep, wallet: WalletDep
) -> None:
    await service.confirm_seed(session, wallet, auth, body.words)


@router.post(
    "/wallet/import",
    status_code=HTTPStatus.NO_CONTENT,
    summary="Steps 2 and 3: restore an existing wallet",
    description="Replaces creation and confirmation. Only testnet wallets are supported.",
    responses=error_responses(*_STEP_ERRORS, SamePasswordError, InvalidSeedError),
)
async def import_wallet(
    body: ImportWalletRequest, auth: AccountantDep, session: SessionDep, wallet: WalletDep
) -> None:
    await service.import_wallet(
        session, wallet, auth, body.seed_phrase, body.password, body.birthday_height
    )


@router.post(
    "/complete",
    response_model=CompanySettingsResponse,
    summary="Step 4: save the settings and finish",
    description="After this call the wizard is closed forever.",
    responses=error_responses(*_STEP_ERRORS, InsecureUrlError),
)
async def complete(
    body: CompanySettingsRequest, auth: AccountantDep, session: SessionDep, wallet: WalletDep
) -> CompanySettingsResponse:
    return _settings_response(await service.complete(session, wallet, auth, body))


@settings_router.get(
    "",
    response_model=CompanySettingsResponse,
    summary="Get company settings",
    description="Accountant only.",
    responses=error_responses(*_ACCESS_ERRORS),
)
async def get_company_settings(auth: AccountantDep) -> CompanySettingsResponse:
    return _settings_response(auth.company)


@settings_router.patch(
    "",
    response_model=CompanySettingsResponse,
    summary="Change company settings",
    description="Missing fields stay unchanged. The currency is fixed after the setup.",
    responses=error_responses(*_ACCESS_ERRORS, InsecureUrlError),
)
async def update_company_settings(
    body: UpdateSettingsRequest, auth: AccountantDep, session: SessionDep
) -> CompanySettingsResponse:
    return _settings_response(await service.update_settings(session, auth, body))


@settings_router.post(
    "/check-url",
    response_model=CheckUrlResponse,
    summary="Check the public address",
    description=(
        "The server opens its own address. A negative answer is a warning and not a ban: a server "
        "behind some routers cannot see itself although employees can. Nothing is saved."
    ),
    responses=error_responses(*_ACCESS_ERRORS),
)
async def check_url(body: CheckUrlRequest, auth: AccountantDep) -> CheckUrlResponse:
    problem = await probe_public_url(body.public_url)
    return CheckUrlResponse(
        public_url=body.public_url,
        reachable=problem is None,
        problem=problem,
        https=body.public_url.startswith("https://"),
        local_only=is_local_url(body.public_url),
    )
