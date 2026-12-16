# SPDX-License-Identifier: AGPL-3.0-or-later
from typing import Literal

from pydantic import BaseModel, Field


class HealthResponse(BaseModel):
    status: Literal["ok"] = Field(description="The API and its database are ready")
    network: str = Field(description="Zcash network of this installation", examples=["testnet"])
