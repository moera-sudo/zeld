# SPDX-License-Identifier: AGPL-3.0-or-later
import ipaddress
from typing import Annotated
from urllib.parse import urlsplit
from zoneinfo import available_timezones

from pydantic import AfterValidator, BaseModel, Field, SecretStr, StringConstraints

from src.features.auth.schemas import Login, NewPassword
from src.features.setup.constants import (
    MAX_PAYOUT_DAY,
    MIN_CONFIRMED_WORDS,
    ConnectionProblem,
    SetupStep,
)
from src.features.team.constants import Currency


def _check_timezone(value: str) -> str:
    if value not in available_timezones():
        raise ValueError("unknown timezone")
    return value


def _normalize_public_url(value: str) -> str:
    try:
        parts = urlsplit(value.strip())
        port = parts.port
    except ValueError:
        raise ValueError("invalid URL") from None
    if parts.scheme not in {"http", "https"} or not parts.hostname:
        raise ValueError("expected http:// or https:// with a host")
    if parts.username or parts.password or parts.query or parts.fragment or parts.path.strip("/"):
        raise ValueError("only scheme, host and port are allowed")
    host = f"[{parts.hostname}]" if ":" in parts.hostname else parts.hostname
    return f"{parts.scheme}://{host}" + (f":{port}" if port else "")


def is_local_url(url: str) -> bool:
    """True when the address works only on the server itself."""
    host = urlsplit(url).hostname or ""
    if host == "localhost" or host.endswith(".localhost"):
        return True
    try:
        return ipaddress.ip_address(host).is_loopback
    except ValueError:
        return False


CompanyName = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=200)]
Timezone = Annotated[
    str, AfterValidator(_check_timezone), Field(description="IANA name", examples=["Asia/Almaty"])
]
PublicUrl = Annotated[
    str,
    Field(
        max_length=255,
        description="Address that employees open, without a path",
        examples=["https://zeld.company.example"],
    ),
    AfterValidator(_normalize_public_url),
]
PayoutDay = Annotated[
    int, Field(ge=1, le=MAX_PAYOUT_DAY, description="Day of month when payouts start")
]
WalletPassword = Annotated[
    SecretStr,
    Field(min_length=12, max_length=128, description="Encrypts the spending key, 12+ characters"),
]
SeedWord = Annotated[SecretStr, Field(min_length=1, max_length=16)]


class SetupStatusResponse(BaseModel):
    step: SetupStep = Field(description="The step to show in the wizard")
    network: str = Field(examples=["testnet"])


class CreateCompanyRequest(BaseModel):
    setup_code: Annotated[SecretStr, Field(max_length=64, description="Printed by the server")]
    company_name: CompanyName
    currency: Currency = Field(description="Currency in which salaries are set")
    timezone: Timezone
    login: Login
    password: NewPassword


class ConnectionStatusResponse(BaseModel):
    connected: bool = Field(description="The wallet can reach lightwalletd")
    network: str
    synced: bool
    chain_height: int
    scanned_height: int


class CreateWalletRequest(BaseModel):
    password: WalletPassword


class CreateWalletResponse(BaseModel):
    seed_phrase: list[str] = Field(description="Shown only once, the server does not store it")
    birthday_height: int = Field(description="Write it down too, it makes a restore much faster")


class ConfirmSeedRequest(BaseModel):
    words: dict[Annotated[int, Field(ge=1, le=24)], SeedWord] = Field(
        min_length=MIN_CONFIRMED_WORDS,
        max_length=24,
        description="Position of a word, starting from 1, and the word itself",
        examples=[{"3": "apple", "11": "bridge", "20": "candle"}],
    )


class ImportWalletRequest(BaseModel):
    seed_phrase: Annotated[SecretStr, Field(min_length=1, max_length=400)]
    password: WalletPassword
    birthday_height: int | None = Field(
        default=None, ge=0, description="First block to scan, the whole chain when empty"
    )


class CompanySettingsRequest(BaseModel):
    public_url: PublicUrl
    payout_day: PayoutDay


class CompanySettingsResponse(BaseModel):
    company_name: str
    currency: Currency
    timezone: str
    public_url: str | None
    payout_day: int


class UpdateSettingsRequest(BaseModel):
    """Only the passed fields are changed."""

    company_name: CompanyName | None = None
    timezone: Timezone | None = None
    public_url: PublicUrl | None = None
    payout_day: PayoutDay | None = None


class CheckUrlRequest(BaseModel):
    public_url: PublicUrl


class CheckUrlResponse(BaseModel):
    public_url: str = Field(description="Normalized address")
    reachable: bool = Field(description="The server has opened its own address successfully")
    problem: ConnectionProblem | None = None
    https: bool = Field(description="Without HTTPS passwords can be read inside the network")
    local_only: bool = Field(description="The address works only on the server itself")
