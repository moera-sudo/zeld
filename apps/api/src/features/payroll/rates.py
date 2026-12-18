# SPDX-License-Identifier: AGPL-3.0-or-later
# Live ZEC/fiat quotes used by payroll approval, with a bounded stale fallback.

import asyncio
import json
import logging
import time
from dataclasses import dataclass
from datetime import UTC, datetime
from decimal import Decimal, DecimalException
from typing import Protocol

import httpx

from src.features.payroll.config import payroll_settings
from src.features.team.constants import Currency

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class RateQuote:
    fiat_per_zec: Decimal
    observed_at: datetime
    source: str


class ExchangeRateProvider(Protocol):
    async def get_rates(self, currencies: set[Currency]) -> dict[Currency, RateQuote]: ...


class RateUnavailableError(RuntimeError):
    """No sufficiently recent market rate is available."""


class CoinGeckoRateProvider:
    def __init__(self) -> None:
        self._cache: dict[Currency, tuple[RateQuote, float]] = {}
        self._lock = asyncio.Lock()

    async def get_rates(self, currencies: set[Currency]) -> dict[Currency, RateQuote]:
        if not currencies:
            return {}
        async with self._lock:
            now = time.monotonic()
            missing = {
                currency
                for currency in currencies
                if currency not in self._cache
                or now - self._cache[currency][1] >= payroll_settings.rates_cache_seconds
            }
            if missing:
                try:
                    fresh = await self._fetch(missing)
                except (
                    httpx.HTTPError,
                    ValueError,
                    KeyError,
                    TypeError,
                    DecimalException,
                    OverflowError,
                    OSError,
                ) as exc:
                    logger.warning("Could not refresh exchange rates: %s", type(exc).__name__)
                    fresh = {}
                for currency, quote in fresh.items():
                    self._cache[currency] = (quote, now)

            result: dict[Currency, RateQuote] = {}
            for currency in currencies:
                cached = self._cache.get(currency)
                if cached is None:
                    raise RateUnavailableError("No exchange rate is available")
                quote, cached_at = cached
                max_age = payroll_settings.rates_max_age_seconds
                if now - cached_at > max_age:
                    raise RateUnavailableError("The cached exchange rate is too old")
                if (datetime.now(UTC) - quote.observed_at).total_seconds() > max_age:
                    raise RateUnavailableError("The market exchange rate is stale")
                result[currency] = quote
            return result

    async def _fetch(self, currencies: set[Currency]) -> dict[Currency, RateQuote]:
        codes = ",".join(currency.value.lower() for currency in sorted(currencies))
        async with httpx.AsyncClient(timeout=payroll_settings.rates_timeout_seconds) as client:
            response = await client.get(
                payroll_settings.rates_url,
                params={"ids": "zcash", "vs_currencies": codes, "include_last_updated_at": "true"},
                headers={"accept": "application/json"},
            )
            response.raise_for_status()
        payload = json.loads(response.content, parse_float=Decimal)
        coin = payload["zcash"]
        observed_at = datetime.fromtimestamp(int(coin["last_updated_at"]), UTC)
        return {
            currency: RateQuote(
                fiat_per_zec=Decimal(str(coin[currency.value.lower()])),
                observed_at=observed_at,
                source="coingecko",
            )
            for currency in currencies
        }


class MockExchangeRateProvider:
    def __init__(self, quotes: dict[Currency, RateQuote]) -> None:
        self.quotes = quotes

    async def get_rates(self, currencies: set[Currency]) -> dict[Currency, RateQuote]:
        return {currency: self.quotes[currency] for currency in currencies}


exchange_rate_provider: ExchangeRateProvider = CoinGeckoRateProvider()


def get_exchange_rate_provider() -> ExchangeRateProvider:
    return exchange_rate_provider
