# SPDX-License-Identifier: AGPL-3.0-or-later
"""Behaviour that every WalletClient must follow. Stage 6 runs it against the real service."""

import asyncio

import pytest
from pydantic import SecretStr, ValidationError

from src.wallet.constants import SendState
from src.wallet.exceptions import (
    AccountNotFoundError,
    FundsPendingError,
    IdempotencyConflictError,
    InsufficientFundsError,
    InvalidRecipientError,
    InvalidSeedError,
    SeedNotConfirmedError,
    WalletAlreadyExistsError,
    WalletLockedError,
    WalletNotInitializedError,
    WalletSyncingError,
    WalletTimeoutError,
    WalletUnavailableError,
    WrongSeedWordsError,
    WrongWalletPasswordError,
)
from src.wallet.mock import MockFault
from src.wallet.mock_chain import random_address
from src.wallet.schemas import SendRequest
from tests.wallet.conftest import PASSWORD, Harness

TAZ = 100_000_000
FEE = 2_000


def payment(key: str = "salary:e1:p1", amount: int = TAZ, to: str = "", memo: str = "m"):  # type: ignore[no-untyped-def]
    return SendRequest(to=to or random_address(), amount_zat=amount, memo=memo, idempotency_key=key)


async def test_wallet_creation(wallet: Harness) -> None:
    with pytest.raises(WalletNotInitializedError):
        await wallet.client.get_address("any")
    assert not (await wallet.client.get_status()).initialized

    created = await wallet.client.create_wallet(PASSWORD)
    # The first seed phrase was lost before the confirmation, so the wallet is created again
    replaced, created = created, await wallet.client.create_wallet(PASSWORD)
    assert replaced.account_id != created.account_id
    words = created.seed_phrase.get_secret_value().split()
    assert len(words) == 24
    assert words[0] not in repr(created)

    # No address before the seed phrase is confirmed, so money cannot be lost
    with pytest.raises(SeedNotConfirmedError):
        await wallet.client.get_address(created.account_id)
    with pytest.raises(WrongSeedWordsError):
        await wallet.client.confirm_seed({1: SecretStr("wrong")})
    with pytest.raises(WrongSeedWordsError):
        await wallet.client.confirm_seed({})

    await wallet.client.confirm_seed({3: SecretStr(words[2])})
    assert (await wallet.client.get_address(created.account_id)).startswith("utest1")
    status = await wallet.client.get_status()
    assert status.initialized and status.seed_confirmed and not status.locked
    assert status.account_id == created.account_id

    with pytest.raises(WalletAlreadyExistsError):
        await wallet.client.create_wallet(PASSWORD)


async def test_import(wallet: Harness) -> None:
    with pytest.raises(InvalidSeedError):
        await wallet.client.import_wallet(SecretStr("too short"), PASSWORD)
    imported = await wallet.client.import_wallet(SecretStr("word " * 24), PASSWORD, 4_000_000)
    assert await wallet.client.get_address(imported.account_id)


async def test_lock_and_unlock(wallet: Harness) -> None:
    await wallet.set_up(5 * TAZ)
    await wallet.client.lock()
    with pytest.raises(WalletLockedError):
        await wallet.client.send(wallet.account_id, payment())
    with pytest.raises(WrongWalletPasswordError):
        await wallet.client.unlock(SecretStr("nope"))
    assert (await wallet.client.get_status()).locked

    # Reading works without the password
    assert (await wallet.client.get_balance(wallet.account_id)).spendable_zat == 5 * TAZ
    await wallet.client.unlock(PASSWORD)
    await wallet.client.send(wallet.account_id, payment())


async def test_deposit_needs_confirmations(wallet: Harness) -> None:
    await wallet.set_up()
    wallet.chain.deposit(TAZ, memo="top-up")
    wallet.chain.mine(9)
    balance = await wallet.client.get_balance(wallet.account_id)
    assert (balance.spendable_zat, balance.pending_zat) == (0, TAZ)

    wallet.chain.mine()
    balance = await wallet.client.get_balance(wallet.account_id)
    assert (balance.spendable_zat, balance.pending_zat) == (TAZ, 0)

    [incoming] = await wallet.client.list_incoming(wallet.account_id)
    assert (incoming.amount_zat, incoming.memo) == (TAZ, "top-up")
    assert incoming.height is not None
    assert await wallet.client.list_incoming(wallet.account_id, incoming.height + 1) == []


async def test_unknown_account(wallet: Harness) -> None:
    await wallet.set_up(TAZ)
    with pytest.raises(AccountNotFoundError):
        await wallet.client.get_balance("other")
    with pytest.raises(AccountNotFoundError):
        await wallet.client.send("other", payment())


async def test_successful_payment(wallet: Harness) -> None:
    await wallet.set_up(5 * TAZ)
    sent = await wallet.client.send(wallet.account_id, payment(memo="зарплата"))
    assert (sent.state, sent.confirmations, sent.attempt) == (SendState.BROADCAST, 0, 1)
    assert sent.txid and await wallet.client.get_sent_memo(sent.txid) == "зарплата"

    wallet.chain.mine(3)
    result = await wallet.client.get_send_by_key("salary:e1:p1")
    assert result and (result.state, result.confirmations) == (SendState.MINED, 3)
    balance = await wallet.client.get_balance(wallet.account_id)
    assert balance.spendable_zat == 4 * TAZ - FEE


async def test_unknown_key_and_txid(wallet: Harness) -> None:
    await wallet.set_up()
    assert await wallet.client.get_send_by_key("salary:none") is None
    assert await wallet.client.get_sent_memo("00" * 32) is None


async def test_repeat_returns_the_same_transaction(wallet: Harness) -> None:
    await wallet.set_up(5 * TAZ, 5 * TAZ)
    request = payment()
    first = await wallet.client.send(wallet.account_id, request)
    results = await asyncio.gather(
        *(wallet.client.send(wallet.account_id, request) for _ in range(5))
    )
    assert {result.txid for result in results} == {first.txid}

    # A repeat is answered even when a new payment would be impossible
    await wallet.client.lock()
    assert (await wallet.client.send(wallet.account_id, request)).txid == first.txid


async def test_same_key_with_other_data_is_refused(wallet: Harness) -> None:
    await wallet.set_up(5 * TAZ)
    address = random_address()
    await wallet.client.send(wallet.account_id, payment(to=address))
    for changed in (
        payment(to=address, amount=TAZ + 1),
        payment(to=address, memo="other"),
        payment(to=random_address()),
    ):
        with pytest.raises(IdempotencyConflictError):
            await wallet.client.send(wallet.account_id, changed)


async def test_not_enough_money_leaves_no_record(wallet: Harness) -> None:
    await wallet.set_up(TAZ)
    request = payment(amount=TAZ)
    # The fee does not fit
    with pytest.raises(InsufficientFundsError):
        await wallet.client.send(wallet.account_id, request)
    assert await wallet.client.get_send_by_key(request.idempotency_key) is None

    wallet.chain.deposit(TAZ)
    wallet.chain.mine(10)
    assert (await wallet.client.send(wallet.account_id, request)).attempt == 1


async def test_waiting_for_change_is_a_separate_error(wallet: Harness) -> None:
    await wallet.set_up(5 * TAZ)
    await wallet.client.send(wallet.account_id, payment("salary:e1:p1"))
    second = payment("salary:e2:p1")
    with pytest.raises(FundsPendingError):
        await wallet.client.send(wallet.account_id, second)

    wallet.chain.mine(3)
    await wallet.client.send(wallet.account_id, second)


async def test_several_notes_allow_payments_in_a_row(wallet: Harness) -> None:
    await wallet.set_up(2 * TAZ, 2 * TAZ, 2 * TAZ)
    for number in range(3):
        await wallet.client.send(wallet.account_id, payment(f"salary:e{number}:p1"))


async def test_fee(wallet: Harness) -> None:
    await wallet.set_up(TAZ, TAZ, TAZ)
    account, to = wallet.account_id, random_address()
    assert await wallet.client.estimate_fee(account, to, 1_000) == FEE
    assert await wallet.client.estimate_fee(account, to, 2 * TAZ + 1) == 3_000
    await wallet.client.lock()
    assert await wallet.client.estimate_fee(account, to, 100 * TAZ) >= FEE


@pytest.mark.parametrize(
    "address",
    ["garbage", "u1" + "q" * 100, "ztestsapling1" + "q" * 75, "tm" + "A" * 33],
)
async def test_bad_recipient(wallet: Harness, address: str) -> None:
    await wallet.set_up(5 * TAZ)
    with pytest.raises(InvalidRecipientError):
        await wallet.client.send(wallet.account_id, payment(to=address))


async def test_validate_address(wallet: Harness) -> None:
    good = await wallet.client.validate_address(random_address())
    assert (good.valid, good.network, good.has_orchard) == (True, "testnet", True)
    mainnet = await wallet.client.validate_address("u1" + "q" * 100)
    assert (mainnet.valid, mainnet.network) == (True, "mainnet")
    transparent = await wallet.client.validate_address("tm" + "A" * 33)
    assert transparent.valid and not transparent.has_orchard
    assert not (await wallet.client.validate_address("garbage")).valid


async def test_syncing_wallet_does_not_send(wallet: Harness) -> None:
    await wallet.set_up(5 * TAZ)
    wallet.chain.synced = False
    with pytest.raises(WalletSyncingError):
        await wallet.client.send(wallet.account_id, payment())


async def test_lost_answer_does_not_pay_twice(wallet: Harness) -> None:
    await wallet.set_up(5 * TAZ, 5 * TAZ)
    request = payment()
    wallet.chain.fail_next(MockFault.TIMEOUT_AFTER_SEND)
    with pytest.raises(WalletTimeoutError) as error:
        await wallet.client.send(wallet.account_id, request)
    assert error.value.outcome_unknown

    known = await wallet.client.get_send_by_key(request.idempotency_key)
    repeated = await wallet.client.send(wallet.account_id, request)
    assert known and known.txid == repeated.txid


async def test_lost_request_can_be_repeated(wallet: Harness) -> None:
    await wallet.set_up(5 * TAZ)
    request = payment()
    wallet.chain.fail_next(MockFault.TIMEOUT_BEFORE_SEND)
    with pytest.raises(WalletTimeoutError):
        await wallet.client.send(wallet.account_id, request)
    assert await wallet.client.get_send_by_key(request.idempotency_key) is None
    assert (await wallet.client.send(wallet.account_id, request)).attempt == 1


async def test_unavailable_wallet(wallet: Harness) -> None:
    wallet.chain.fail_next(MockFault.UNAVAILABLE)
    with pytest.raises(WalletUnavailableError) as error:
        await wallet.client.get_status()
    assert not error.value.outcome_unknown


async def test_new_attempt_only_after_proven_expiry(wallet: Harness) -> None:
    await wallet.set_up(5 * TAZ)
    request = payment()
    wallet.chain.chain.mining_paused = True
    first = await wallet.client.send(wallet.account_id, request)

    # The expiry height has passed, the safety margin has not
    wallet.chain.mine(130)
    waiting = await wallet.client.send(wallet.account_id, request)
    assert (waiting.txid, waiting.state) == (first.txid, SendState.BROADCAST)

    wallet.chain.mine()
    expired = await wallet.client.get_send_by_key(request.idempotency_key)
    assert expired and expired.state is SendState.EXPIRED
    assert (await wallet.client.get_balance(wallet.account_id)).spendable_zat == 5 * TAZ

    # Even a replacement must carry the same data
    with pytest.raises(IdempotencyConflictError):
        await wallet.client.send(wallet.account_id, payment(amount=1))

    wallet.chain.chain.mining_paused = False
    second = await wallet.client.send(wallet.account_id, request)
    assert second.attempt == 2 and second.txid != first.txid
    wallet.chain.mine()
    result = await wallet.client.get_send_by_key(request.idempotency_key)
    assert result and (result.state, result.attempt) == (SendState.MINED, 2)


def test_invalid_request_hides_its_data() -> None:
    with pytest.raises(ValidationError) as error:
        payment(memo="secret" * 100)
    assert "secretsecret" not in str(error.value)
    assert payment(memo="я" * 256).memo
    with pytest.raises(ValidationError):
        payment(memo="я" * 257)
    with pytest.raises(ValidationError):
        payment(amount=0)
    assert str(TAZ) not in repr(payment())
