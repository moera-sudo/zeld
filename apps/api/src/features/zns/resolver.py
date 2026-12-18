# SPDX-License-Identifier: AGPL-3.0-or-later
# Resolves a ZNS name to a Unified Address: through the indexer JSON-RPC or an in-memory mock.
import asyncio
import logging
import re
import time
from functools import lru_cache
from typing import Any, Protocol

import httpx

from src.features.zns.config import ZnsSettings, zns_settings
from src.features.zns.constants import ZnsBackend
from src.features.zns.exceptions import InvalidZnsNameError, ZnsUnavailableError

logger = logging.getLogger(__name__)

NAME_PATTERN = re.compile(r"^[a-z0-9][a-z0-9._-]{0,63}$")
# People often write the name with the suffix of the wallet that shows it
NAME_SUFFIXES = (".zcash", ".zec")


def normalize_name(name: str) -> str:
    normalized = name.strip().lower()
    for suffix in NAME_SUFFIXES:
        normalized = normalized.removesuffix(suffix)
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
    """Downloads the whole list of names and searches it locally.

    **Important: `resolve` of the indexer is not used, it would tell the indexer which names
    the company looks up, i.e. who is on its payroll.
    """

    def __init__(
        self, settings: ZnsSettings, transport: httpx.AsyncBaseTransport | None = None
    ) -> None:
        self._settings = settings
        # Tests pass a mock transport, otherwise the network is used
        self._transport = transport
        self._names: dict[str, str] = {}
        self._loaded_at: float | None = None
        self._lock = asyncio.Lock()

    async def resolve(self, name: str) -> str | None:
        names = await self._current_names()
        return names.get(name)

    async def _current_names(self) -> dict[str, str]:
        async with self._lock:
            fresh = (
                self._loaded_at is not None
                and time.monotonic() - self._loaded_at < self._settings.zns_cache_seconds
            )
            if not fresh:
                async with httpx.AsyncClient(
                    timeout=self._settings.zns_timeout_seconds, transport=self._transport
                ) as client:
                    await self._check_status(client)
                    self._names = await self._load_names(client)
                self._loaded_at = time.monotonic()
            return self._names

    async def _check_status(self, client: httpx.AsyncClient) -> None:
        status = await self._call(client, "status", {})
        expected_key = self._settings.zns_registry_viewing_key
        if expected_key and status.get("viewing_key") != expected_key:
            logger.error("ZNS indexer reports another registry, its answers are not trusted")
            raise ZnsUnavailableError
        if status.get("synced") is not True:
            # A lagging indexer may miss the newest changes, the test transfer still protects
            logger.warning("ZNS indexer is not fully synced")

    async def _load_names(self, client: httpx.AsyncClient) -> dict[str, str]:
        names: dict[str, str] = {}
        now = time.time()
        offset = 0
        while True:
            page = await self._call(
                client, "list_names", {"limit": self._settings.zns_page_size, "offset": offset}
            )
            items, total = page.get("items"), page.get("total")
            if not isinstance(items, list) or not isinstance(total, int):
                raise ZnsUnavailableError
            for item in items:
                parsed = _parse_item(item, now)
                if parsed is not None:
                    names[parsed[0]] = parsed[1]
            offset += len(items)
            if not items or offset >= total:
                break
            if offset >= self._settings.zns_max_names:
                logger.warning("ZNS indexer lists more names than allowed, the rest is skipped")
                break
        logger.debug("ZNS names loaded: %s", len(names))
        return names

    async def _call(
        self, client: httpx.AsyncClient, method: str, params: dict[str, object]
    ) -> dict[str, Any]:
        body = {"jsonrpc": "2.0", "id": 1, "method": method, "params": params}
        try:
            response = await client.post(self._settings.zns_indexer_url, json=body)
        except httpx.HTTPError as exc:
            logger.warning("ZNS indexer is unreachable: %s", type(exc).__name__)
            raise ZnsUnavailableError from exc
        if not response.is_success:
            logger.warning("ZNS indexer answered HTTP %s", response.status_code)
            raise ZnsUnavailableError
        try:
            answer = response.json()
        except ValueError as exc:
            raise ZnsUnavailableError from exc
        result = answer.get("result") if isinstance(answer, dict) else None
        if not isinstance(result, dict):
            logger.warning("ZNS indexer gave no result for %s", method)
            raise ZnsUnavailableError
        return result


def _parse_item(item: object, now: float) -> tuple[str, str] | None:
    """Name and address of one registered name, None for an expired or malformed one."""
    if not isinstance(item, dict):
        return None
    name, address, expires_at = item.get("name"), item.get("address"), item.get("expires_at")
    if not isinstance(name, str) or not isinstance(address, str) or not address.strip():
        return None
    try:
        if expires_at is not None and float(expires_at) <= now:
            return None
    except TypeError, ValueError:
        return None
    return name.strip().lower(), address.strip()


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
