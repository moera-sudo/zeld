# SPDX-License-Identifier: AGPL-3.0-or-later
import secrets
import ssl

import httpx

from src.features.setup.constants import (
    CONNECTION_CHECK_TIMEOUT_SECONDS,
    SETUP_CODE_ALPHABET,
    SETUP_CODE_GROUP_LENGTH,
    SETUP_CODE_GROUPS,
    ConnectionProblem,
)


def generate_setup_code() -> str:
    return "-".join(
        "".join(secrets.choice(SETUP_CODE_ALPHABET) for _ in range(SETUP_CODE_GROUP_LENGTH))
        for _ in range(SETUP_CODE_GROUPS)
    )


def normalize_setup_code(code: str) -> str:
    return "".join(code.split()).replace("-", "").upper()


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
            timeout=CONNECTION_CHECK_TIMEOUT_SECONDS,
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
