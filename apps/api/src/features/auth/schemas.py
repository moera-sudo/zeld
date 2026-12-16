# SPDX-License-Identifier: AGPL-3.0-or-later
import uuid
from typing import Annotated, Literal

from pydantic import AfterValidator, BaseModel, Field, SecretStr, StringConstraints

from src.features.auth.constants import Role

Login = Annotated[
    str,
    StringConstraints(
        strip_whitespace=True,
        to_lower=True,
        min_length=3,
        max_length=254,
        pattern=r"^[A-Za-z0-9._@+-]+$",
    ),
    Field(description="Email or username, case-insensitive", examples=["accountant@example.com"]),
]


def _not_blank(value: SecretStr) -> SecretStr:
    if not value.get_secret_value().strip():
        raise ValueError("must not consist of spaces")
    return value


NewPassword = Annotated[
    SecretStr,
    Field(min_length=10, max_length=128, description="10 to 128 characters"),
    AfterValidator(_not_blank),
]
# Existing passwords are only limited in size, so the rules above can change later
AnyPassword = Annotated[SecretStr, Field(min_length=1, max_length=128)]


class LoginRequest(BaseModel):
    login: Annotated[str, StringConstraints(strip_whitespace=True, to_lower=True, max_length=254)]
    password: AnyPassword


class PasswordConfirmRequest(BaseModel):
    password: AnyPassword


class TokenResponse(BaseModel):
    access_token: str = Field(description="Send it as `Authorization: Bearer <token>`")
    token_type: Literal["bearer"] = "bearer"  # noqa: S105
    expires_in: int = Field(description="Lifetime in seconds", examples=[900])


class PasswordConfirmResponse(BaseModel):
    expires_in: int = Field(
        description="Seconds during which sensitive actions are allowed", examples=[300]
    )


class MeCompany(BaseModel):
    id: uuid.UUID
    name: str


class MeResponse(BaseModel):
    id: uuid.UUID
    login: str
    role: Role
    company: MeCompany
