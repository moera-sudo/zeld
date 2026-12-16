# SPDX-License-Identifier: AGPL-3.0-or-later
# Setup code, checks of the timezone and of the public address.
import ipaddress
import secrets
import ssl
from urllib.parse import urlsplit
from zoneinfo import available_timezones

import httpx

from src.features.setup.config import setup_settings
from src.features.setup.constants import ConnectionProblem


def generate_setup_code() -> str:
    # The code is typed by hand, so there are no similar characters like 0 and O, 1 and I
    alphabet = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"
    groups = [
        "".join(secrets.choice(alphabet) for _ in range(setup_settings.setup_code_group_length))
        for _ in range(setup_settings.setup_code_groups)
    ]
    return "-".join(groups)


def normalize_setup_code(code: str) -> str:
    return "".join(code.split()).replace("-", "").upper()


def check_timezone(value: str) -> str:
    if value not in available_timezones():
        raise ValueError("unknown timezone")
    return value


def normalize_public_url(value: str) -> str:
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


def _is_certificate_error(error: BaseException | None) -> bool:
    while error is not None:
        if isinstance(error, ssl.SSLCertVerificationError):
            return True
        error = error.__cause__ or error.__context__
    return False


async def probe_public_url(
    url: str, transport: httpx.AsyncBaseTransport | None = None
) -> ConnectionProblem | None:
    """Open the health endpoint through the public address. The answer itself is never returned."""
    try:
        async with httpx.AsyncClient(
            timeout=setup_settings.setup_url_check_timeout_seconds,
            follow_redirects=False,
            trust_env=False,
            transport=transport,
        ) as http:
            response = await http.get(f"{url}/api/health")
    except (httpx.HTTPError, httpx.InvalidURL) as exc:
        if _is_certificate_error(exc):
            return ConnectionProblem.CERTIFICATE
        return ConnectionProblem.UNREACHABLE
    try:
        body = response.json()
    except ValueError:
        return ConnectionProblem.NOT_ZELD
    if not response.is_success or not isinstance(body, dict) or "network" not in body:
        return ConnectionProblem.NOT_ZELD
    return None
