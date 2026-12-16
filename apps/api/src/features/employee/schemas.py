# SPDX-License-Identifier: AGPL-3.0-or-later
from datetime import datetime
from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field, SecretStr, StringConstraints

from src.features.team.constants import AddressStatus, EmployeeStatus


class EmployeeProfileResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    full_name: str
    job_title: str | None
    status: EmployeeStatus


class AddAddressRequest(BaseModel):
    address: Annotated[
        str, StringConstraints(strip_whitespace=True, min_length=1, max_length=1000)
    ] = Field(description="Unified Address with an Orchard receiver", examples=["utest1..."])


class ConfirmAddressRequest(BaseModel):
    code: SecretStr = Field(
        min_length=6, max_length=6, description="6 digits from the memo", examples=["042137"]
    )


class AddressResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    address: str
    status: AddressStatus = Field(
        description=(
            "`pending`: waits for the code, `verified`: receives payouts, `failed`: too many "
            "wrong codes, request a new transfer"
        )
    )
    code_expires_at: datetime = Field(description="After this time request a new transfer")
    attempts_left: int
    verified_at: datetime | None
