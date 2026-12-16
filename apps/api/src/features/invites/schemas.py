# SPDX-License-Identifier: AGPL-3.0-or-later
from datetime import datetime
from typing import Annotated

from pydantic import BaseModel, Field, SecretStr

from src.features.auth.schemas import Login, NewPassword
from src.features.invites.constants import InvitePurpose

InviteToken = Annotated[SecretStr, Field(min_length=1, max_length=100)]
Purpose = Annotated[
    InvitePurpose,
    Field(
        description=(
            "`registration`: the employee has no login yet, `password_reset`: the employee is "
            "already registered"
        )
    ),
]


class InviteResponse(BaseModel):
    url: str = Field(
        description="Shown only once. The token is after #, so browsers never send it to a server",
        examples=["http://192.168.1.10:8000/invite#kZ3v..."],
    )
    purpose: Purpose
    expires_at: datetime


class StartInviteRequest(BaseModel):
    token: InviteToken = Field(description="The part of the link after #")


class StartInviteResponse(BaseModel):
    registration_token: str = Field(description="Send it together with the filled form")
    purpose: Purpose
    company_name: str
    login: str | None = Field(description="Current login, only for `password_reset`")
    expires_in: int = Field(description="Time for the form in seconds", examples=[1800])


class RegisterRequest(BaseModel):
    registration_token: InviteToken
    login: Login
    password: NewPassword


class ResetPasswordRequest(BaseModel):
    registration_token: InviteToken
    password: NewPassword
