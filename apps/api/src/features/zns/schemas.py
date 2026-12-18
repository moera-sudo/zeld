# SPDX-License-Identifier: AGPL-3.0-or-later
from datetime import datetime
from typing import Annotated
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, computed_field

from src.features.zns import problems
from src.features.zns.constants import ZnsBindingStatus
from src.problems import Problem

ZnsName = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=64)]

STATUS_DESCRIPTION = (
    "`pending`: the address of the name waits for the test transfer code, `active`: the name "
    "points to the verified payout address, `changed`: the name points to a new address or "
    "nowhere, payouts are paused until the new address is confirmed"
)


class LinkZnsRequest(BaseModel):
    name: ZnsName = Field(description="ZNS name, e.g. alice", examples=["alice"])


class ZnsBindingResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    name: str
    address: str | None = Field(description="Address of the name at the last check")
    status: ZnsBindingStatus = Field(description=STATUS_DESCRIPTION)
    checked_at: datetime
    changed_at: datetime | None

    @computed_field(description="What the employee has to do, empty for an active name")
    @property
    def problem(self) -> Problem | None:
        return problems.describe_for_employee(self.status)


class LinkZnsResponse(ZnsBindingResponse):
    test_transfer_sent: bool = Field(
        description="True: confirm the code from the memo at POST /api/employee/address/confirm"
    )


class CompanyZnsBinding(BaseModel):
    """What the accountant sees: no addresses."""

    model_config = ConfigDict(from_attributes=True)

    employee_id: UUID
    name: str
    status: ZnsBindingStatus = Field(description=STATUS_DESCRIPTION)
    checked_at: datetime
    changed_at: datetime | None

    @computed_field(description="Why payouts of the employee wait, empty for an active name")
    @property
    def problem(self) -> Problem | None:
        return problems.describe_for_accountant(self.status)


class ZnsRefreshResponse(BaseModel):
    checked: int = Field(description="Names resolved successfully")
    changed: int = Field(description="Names with a new address, their payouts are paused")
    failed: int = Field(description="Names that could not be checked, nothing was changed")


class DevZnsRequest(BaseModel):
    address: str = Field(min_length=1, max_length=1000, examples=["utest1..."])
