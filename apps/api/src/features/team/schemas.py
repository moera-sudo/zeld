# SPDX-License-Identifier: AGPL-3.0-or-later
import uuid
from datetime import datetime
from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, field_validator

from src.features.team.constants import EmployeeStatus

FullName = Annotated[
    str,
    StringConstraints(strip_whitespace=True, min_length=1, max_length=200),
    Field(description="Encrypted in the database", examples=["Aigerim Sadykova"]),
]
Nickname = Annotated[
    str,
    StringConstraints(strip_whitespace=True, min_length=1, max_length=64),
    Field(description="Short name for lists, only the accountant sees it", examples=["Aika"]),
]
JobTitle = Annotated[
    str,
    StringConstraints(strip_whitespace=True, min_length=1, max_length=120),
    Field(examples=["Designer"]),
]


class CreateEmployeeRequest(BaseModel):
    full_name: FullName
    nickname: Nickname | None = None
    job_title: JobTitle | None = None


class UpdateEmployeeRequest(BaseModel):
    """Missing fields stay unchanged, null clears the nickname or the job title."""

    full_name: FullName | None = None
    nickname: Nickname | None = None
    job_title: JobTitle | None = None

    @field_validator("full_name")
    @classmethod
    def require_full_name(cls, value: str | None) -> str:
        # Runs only when the field was sent
        if value is None:
            raise ValueError("the full name cannot be removed")
        return value


class EmployeeResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    full_name: str
    nickname: str | None
    job_title: str | None
    status: EmployeeStatus = Field(
        description=(
            "`invited`: has not registered yet, `pending_verification`: the address is not "
            "confirmed, `active`: can be paid, `paused`: payouts are stopped, `dismissed`: in the "
            "archive, cannot sign in and is not paid"
        )
    )
    created_at: datetime


class DismissEmployeeResponse(BaseModel):
    employee: EmployeeResponse
    cancelled_payouts: int = Field(ge=0, description="Payouts that had not left and are cancelled")
    payouts_in_flight: int = Field(
        ge=0,
        description=(
            "Payouts that may have left already. They are not touched and arrive as usual, or "
            "fail and can be cancelled later on the payouts page"
        ),
    )
