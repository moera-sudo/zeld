# SPDX-License-Identifier: AGPL-3.0-or-later
# Timezone field for request schemas.
from typing import Annotated
from zoneinfo import available_timezones

from pydantic import AfterValidator, Field


def check_timezone(value: str) -> str:
    if value not in available_timezones():
        raise ValueError("unknown timezone")
    return value


Timezone = Annotated[
    str,
    AfterValidator(check_timezone),
    Field(max_length=64, description="IANA name", examples=["Asia/Almaty"]),
]
