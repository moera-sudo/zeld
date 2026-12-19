# SPDX-License-Identifier: AGPL-3.0-or-later
# One-time links: the accountant creates them, employees use them without signing in.
from uuid import UUID

from fastapi import APIRouter, Depends, Response, status
from sqlalchemy.ext.asyncio import AsyncSession

from src.config.database import get_db
from src.dependencies import require_accountant
from src.exceptions import UnauthorizedError, error_responses, private_validation
from src.features.auth.exceptions import AccountantOnlyError, LoginTakenError
from src.features.auth.schemas import TokenResponse
from src.features.auth.service import CurrentAuth
from src.features.auth.utils import build_token_response
from src.features.invites import service as invites_service
from src.features.invites.config import invite_settings
from src.features.invites.exceptions import InvalidInviteError, PublicUrlMissingError
from src.features.invites.schemas import (
    InviteResponse,
    RegisterRequest,
    ResetPasswordRequest,
    StartInviteRequest,
    StartInviteResponse,
)
from src.features.team.exceptions import EmployeeDismissedError, EmployeeNotFoundError

router = APIRouter(tags=["Invites"])


@router.post(
    "/team/employees/{employee_id}/invite",
    response_model=InviteResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create a one-time link for an employee",
    description=(
        "Accountant only. Without a login the link is for registration, otherwise it resets the "
        "password. The link lives 5 minutes by default and replaces the previous one."
    ),
    responses=error_responses(
        UnauthorizedError,
        AccountantOnlyError,
        EmployeeNotFoundError,
        EmployeeDismissedError,
        PublicUrlMissingError,
    ),
)
async def create_invite(
    employee_id: UUID,
    response: Response,
    auth: CurrentAuth = Depends(require_accountant),
    db: AsyncSession = Depends(get_db),
) -> InviteResponse:
    invite = await invites_service.create_invite(db, auth, employee_id)
    response.headers["Cache-Control"] = "no-store"
    return InviteResponse(url=invite.url, purpose=invite.purpose, expires_at=invite.expires_at)


@router.post(
    "/invites/start",
    response_model=StartInviteResponse,
    summary="Use the link",
    description=(
        "Public. Call it only after a click on the Start button: the link stops working at once. "
        "The returned token allows sending the form during the next 30 minutes by default."
    ),
    responses=error_responses(InvalidInviteError),
)
@private_validation(InvalidInviteError, "token")
async def start_invite(
    payload: StartInviteRequest, response: Response, db: AsyncSession = Depends(get_db)
) -> StartInviteResponse:
    started = await invites_service.start_invite(db, payload.token)
    response.headers["Cache-Control"] = "no-store"
    return StartInviteResponse(
        registration_token=started.registration_token,
        purpose=started.purpose,
        company_name=started.company_name,
        login=started.login,
        expires_in=invite_settings.invite_registration_expire_minutes * 60,
    )


@router.post(
    "/invites/register",
    response_model=TokenResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Register an employee",
    description=(
        "Public, for the `registration` purpose. Creates the login and signs the employee in. "
        "The next step is the payout address. After `login_taken` the form can be sent again."
    ),
    responses=error_responses(InvalidInviteError, LoginTakenError),
)
@private_validation(InvalidInviteError, "registration_token")
async def register(
    payload: RegisterRequest, response: Response, db: AsyncSession = Depends(get_db)
) -> TokenResponse:
    tokens = await invites_service.register(db, payload)
    return build_token_response(response, tokens)


@router.post(
    "/invites/reset-password",
    response_model=TokenResponse,
    summary="Set a new password",
    description=(
        "Public, for the `password_reset` purpose. Signs the employee in and ends the sessions "
        "on all other devices."
    ),
    responses=error_responses(InvalidInviteError),
)
@private_validation(InvalidInviteError, "registration_token")
async def reset_password(
    payload: ResetPasswordRequest, response: Response, db: AsyncSession = Depends(get_db)
) -> TokenResponse:
    tokens = await invites_service.reset_password(db, payload)
    return build_token_response(response, tokens)
