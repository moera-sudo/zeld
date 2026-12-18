# SPDX-License-Identifier: AGPL-3.0-or-later
# Plain explanations shared by errors and states: what happens and who has to act.
from dataclasses import dataclass
from enum import StrEnum

from pydantic import BaseModel, Field


class Resolution(StrEnum):
    """Who has to act, so the interface can show the right button or hint."""

    # Nothing to do, Zeld continues on its own or the request can be repeated later
    WAIT = "wait"
    TOP_UP = "top_up"
    UNLOCK_WALLET = "unlock_wallet"
    # The administrator of the server: zeld status, zeld logs
    CHECK_SERVER = "check_server"
    # The employee confirms an address or a ZNS name in the cabinet
    EMPLOYEE = "employee"
    # The accountant checks the data, e.g. the employee card, then repeats
    ACCOUNTANT = "accountant"


RESOLUTION_DESCRIPTION = (
    "`wait`: Zeld continues on its own or repeat later, `top_up`: add money to the company "
    "account, `unlock_wallet`: enter the wallet password, `check_server`: the server "
    "administrator runs zeld status, `employee`: the employee acts in the cabinet, "
    "`accountant`: the accountant checks the data"
)


class Problem(BaseModel):
    """Why something waits or failed. Errors of the API have the same three fields."""

    code: str = Field(description="Stable machine-readable code", examples=["insufficient_funds"])
    message: str = Field(description="What happens and what to do, in plain words")
    resolution: Resolution = Field(description=RESOLUTION_DESCRIPTION)


@dataclass(frozen=True)
class ProblemText:
    message: str
    resolution: Resolution


def explain(
    texts: dict[str, ProblemText], code: str | None, fallback: ProblemText
) -> Problem | None:
    """The explanation of a code from a feature's texts, None for no code."""
    if not code:
        return None
    text = texts.get(code, fallback)
    return Problem(code=code, message=text.message, resolution=text.resolution)
