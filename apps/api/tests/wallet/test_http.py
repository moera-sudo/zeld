# SPDX-License-Identifier: AGPL-3.0-or-later
import logging
from collections.abc import Callable

import httpx
import pytest
from pydantic import SecretStr

from src.wallet.exceptions import (
    WALLET_ERRORS,
    WalletError,
    WalletProtocolError,
    WalletTimeoutError,
    WalletUnavailableError,
)
from src.wallet.http import HttpWalletClient


def client_with(handler: Callable[[httpx.Request], httpx.Response]) -> HttpWalletClient:
    transport = httpx.MockTransport(handler)
    return HttpWalletClient(httpx.AsyncClient(transport=transport, base_url="http://wallet"))


@pytest.mark.parametrize(
    ("raised", "expected"),
    [
        (httpx.ConnectError("x"), WalletUnavailableError),
        (httpx.ConnectTimeout("x"), WalletUnavailableError),
        (httpx.ReadTimeout("x"), WalletTimeoutError),
        (httpx.WriteError("x"), WalletTimeoutError),
        (httpx.RemoteProtocolError("x"), WalletTimeoutError),
    ],
)
async def test_network_errors(raised: Exception, expected: type[WalletError]) -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        raise raised

    with pytest.raises(expected):
        await client_with(handler).get_status()


@pytest.mark.parametrize(
    "response",
    [
        httpx.Response(500, text="panic"),
        httpx.Response(500, json={"code": "something_new"}),
        httpx.Response(401, json=["not", "an", "object"]),
        httpx.Response(200, json={"unexpected": True}),
        httpx.Response(200, text="not json"),
    ],
)
async def test_unexpected_answer_means_unknown_outcome(response: httpx.Response) -> None:
    with pytest.raises(WalletProtocolError) as error:
        await client_with(lambda request: response).get_status()
    assert error.value.outcome_unknown


async def test_broken_answer_does_not_leak_the_seed(caplog: pytest.LogCaptureFixture) -> None:
    response = httpx.Response(200, json={"seed_phrase": "alpha beta gamma"})
    with caplog.at_level(logging.DEBUG), pytest.raises(WalletProtocolError) as error:
        await client_with(lambda request: response).create_wallet(SecretStr("password"))
    assert "alpha" not in caplog.text
    assert error.value.__cause__ is None


def test_only_lost_answers_have_unknown_outcome() -> None:
    unknown = {code for code, error in WALLET_ERRORS.items() if error.outcome_unknown}
    assert unknown == {"wallet_timeout", "wallet_protocol_error"}
