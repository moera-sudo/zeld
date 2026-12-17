# SPDX-License-Identifier: AGPL-3.0-or-later
import time
from datetime import UTC, datetime, timedelta
from decimal import Decimal

import pytest

from src.features.payroll.rates import (
    CACHE_TTL_SECONDS,
    MAX_STALE_SECONDS,
    CoinGeckoRateProvider,
    RateQuote,
    RateUnavailableError,
)
from src.features.team.constants import Currency


async def test_cached_rate_is_used_during_short_provider_outage() -> None:
    provider = CoinGeckoRateProvider()
    quote = RateQuote(Decimal("500.125"), datetime.now(UTC) - timedelta(seconds=45), "coingecko")
    provider._cache[Currency.USD] = (quote, time.monotonic() - 45)

    async def unavailable(currencies: set[Currency]) -> dict[Currency, RateQuote]:
        raise OSError("network unavailable")

    provider._fetch = unavailable  # type: ignore[method-assign]
    result = await provider.get_rates({Currency.USD})

    assert result[Currency.USD] == quote
    assert CACHE_TTL_SECONDS < 45 < MAX_STALE_SECONDS


async def test_stale_rate_is_never_returned() -> None:
    provider = CoinGeckoRateProvider()
    stale = RateQuote(
        Decimal("500"), datetime.now(UTC) - timedelta(seconds=MAX_STALE_SECONDS + 1), "coingecko"
    )
    provider._cache[Currency.USD] = (stale, time.monotonic() - MAX_STALE_SECONDS - 1)

    async def unavailable(currencies: set[Currency]) -> dict[Currency, RateQuote]:
        raise OSError("network unavailable")

    provider._fetch = unavailable  # type: ignore[method-assign]
    with pytest.raises(RateUnavailableError):
        await provider.get_rates({Currency.USD})
