# SPDX-License-Identifier: AGPL-3.0-or-later
# Resolves a ZNS name to a Unified Address: through the indexer HTTP API or an in-memory mock.
import logging
import re
from functools import lru_cache
from typing import Protocol
from urllib.parse import quote

import httpx

from src.features.zns.config import ZnsSettings, zns_settings
from src.features.zns.constants import ZnsBackend
from src.features.zns.exceptions import InvalidZnsNameError, ZnsUnavailableError

logger = logging.getLogger(__name__)

NAME_PATTERN = re.compile(r"^[a-z0-9][a-z0-9._-]{0,63}$")
# Field names of the address in answers of known indexer versions
ADDRESS_FIELDS = ("address", "unified_address", "ua")


def normalize_name(name: str) -> str:
    normalized = name.strip().lower()
    if not NAME_PATTERN.fullmatch(normalized):
        raise InvalidZnsNameError
    return normalized


class ZnsResolver(Protocol):
    async def resolve(self, name: str) -> str | None:
        """The current address of a normalized name, None when it is not registered.

        Raises ZnsUnavailableError when the answer cannot be trusted or received.
        """
        ...


class HttpZnsResolver:
    def __init__(
        self, settings: ZnsSettings, transport: httpx.AsyncBaseTransport | None = None
    ) -> None:
        self._settings = settings
        # Tests pass a mock transport, otherwise the network is used
        self._transport = transport

    async def resolve(self, name: str) -> str | None:
        path = self._settings.zns_resolve_path.format(name=quote(name, safe=""))
        url = self._settings.zns_indexer_url.rstrip("/") + path
        try:
            async with httpx.AsyncClient(
                timeout=self._settings.zns_timeout_seconds, transport=self._transport
            ) as client:
                response = await client.get(url)
        except httpx.HTTPError as exc:
            logger.warning("ZNS indexer is unreachable: %s", type(exc).__name__)
            raise ZnsUnavailableError from exc
        if response.status_code == 404:
            return None
        if not response.is_success:
            logger.warning("ZNS indexer answered HTTP %s", response.status_code)
            raise ZnsUnavailableError
        return _address_from_answer(response)


def _address_from_answer(response: httpx.Response) -> str | None:
    try:
        body = response.json()
    except ValueError as exc:
        raise ZnsUnavailableError from exc
    if body is None:
        return None
    if not isinstance(body, dict):
        raise ZnsUnavailableError
    for field in ADDRESS_FIELDS:
        value = body.get(field)
        if isinstance(value, str) and value.strip():
            return value.strip()
    return None


class MockZnsResolver:
    """Names for development and tests, set through /api/dev/zns or `register`."""

    def __init__(self) -> None:
        self.names: dict[str, str] = {}
        # Set to True to simulate an unreachable indexer
        self.unavailable = False

    def register(self, name: str, address: str) -> None:
        self.names[normalize_name(name)] = address

    def release(self, name: str) -> None:
        self.names.pop(normalize_name(name), None)

    async def resolve(self, name: str) -> str | None:
        if self.unavailable:
            raise ZnsUnavailableError
        return self.names.get(name)


@lru_cache
def get_zns_resolver() -> ZnsResolver:
    if zns_settings.zns_backend is ZnsBackend.HTTP:
        return HttpZnsResolver(zns_settings)
    return MockZnsResolver()
