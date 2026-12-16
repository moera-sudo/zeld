# SPDX-License-Identifier: AGPL-3.0-or-later
import pytest
from httpx import AsyncClient

from src.features.account.utils import build_payment_uri, format_zec
from tests.helpers import WALLET_PASSWORD

TAZ = 100_000_000


async def test_balance_and_top_up(accountant: AsyncClient) -> None:
    account = (await accountant.get("/api/account")).json()
    assert account["spendable_zat"] == 10 * TAZ
    assert account["pending_zat"] == 0
    assert account["synced"] and not account["locked"]

    await accountant.post("/api/dev/wallet/deposit", json={"amount_zat": TAZ})
    assert (await accountant.get("/api/account")).json()["pending_zat"] == TAZ
    await accountant.post("/api/dev/wallet/mine", json={"blocks": 10})
    assert (await accountant.get("/api/account")).json()["spendable_zat"] == 11 * TAZ


async def test_address_and_payment_link(accountant: AsyncClient) -> None:
    body = (await accountant.get("/api/account/address")).json()
    assert body["payment_uri"] == f"zcash:{body['address']}"

    link = {"amount_zat": 150_000_000, "memo": "Top-up"}
    response = await accountant.post("/api/account/payment-link", json=link)
    assert response.json()["payment_uri"] == f"zcash:{body['address']}?amount=1.5&memo=VG9wLXVw"

    for bad in ({"amount_zat": 0}, {"amount_zat": 1, "memo": "я" * 257}):
        response = await accountant.post("/api/account/payment-link", json=bad)
        assert response.status_code == 422


async def test_lock_and_unlock(accountant: AsyncClient) -> None:
    assert (await accountant.post("/api/account/lock")).status_code == 204
    assert (await accountant.get("/api/account")).json()["locked"]
    wrong = await accountant.post("/api/account/unlock", json={"password": "wrong"})
    assert (wrong.status_code, wrong.json()["code"]) == (403, "wrong_wallet_password")
    right = await accountant.post("/api/account/unlock", json={"password": WALLET_PASSWORD})
    assert right.status_code == 204
    assert not (await accountant.get("/api/account")).json()["locked"]


async def test_account_before_setup(new_company: AsyncClient) -> None:
    response = await new_company.get("/api/account")
    assert (response.status_code, response.json()["code"]) == (409, "account_not_ready")


@pytest.mark.parametrize(
    ("amount_zat", "expected"),
    [
        (1, "0.00000001"),
        (25_000_000, "0.25"),
        (TAZ, "1"),
        (10 * TAZ, "10"),
        (2_100_000_000_000_000, "21000000"),
    ],
)
def test_format_zec(amount_zat: int, expected: str) -> None:
    assert format_zec(amount_zat) == expected


def test_payment_uri_matches_the_published_example() -> None:
    # https://appliedzcash.com/basics/payment-links/how-to/
    address = (
        "utest1qzf74qz7g56frxcxlttm475jdqd3wrtzy042kc33myjnhhhzr0mxty70tkzcqfzsfqz0cva4czqy6jz2xvj4"
        "y2xjsrwekpg8r5d6xqua"
    )
    assert build_payment_uri(address, 25_000_000, "Order 1042", "Demo shop", "Two coffees") == (
        f"zcash:{address}?amount=0.25&memo=T3JkZXIgMTA0Mg&label=Demo%20shop&message=Two%20coffees"
    )
    assert build_payment_uri(address, label="Demo shop & café").endswith(
        "?label=Demo%20shop%20%26%20caf%C3%A9"
    )
