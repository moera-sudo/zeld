# SPDX-License-Identifier: AGPL-3.0-or-later
from pydantic import BaseModel, ConfigDict

from src.features.team.constants import EmployeeStatus


class EmployeeProfileResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    full_name: str
    job_title: str | None
    status: EmployeeStatus
