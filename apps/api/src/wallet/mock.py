# SPDX-License-Identifier: AGPL-3.0-or-later
# Wallet without a real network for development and tests.
import asyncio
import logging
import secrets
from enum import StrEnum
from pathlib import Path

from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError
from pydantic import SecretStr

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
from src.wallet.mock_chain import (
    UNTRUSTED_CONFIRMATIONS,
    MockChain,
    Note,
    inspect_address,
    random_address,
    select_notes,
    sum_notes,
)
from src.wallet.schemas import (
    AddressInfo,
    Balance,
    CreatedWallet,
    ImportedWallet,
    IncomingPayment,
    SendRequest,
    SendResult,
    WalletStatus,
)

logger = logging.getLogger(__name__)

SEED_LENGTHS = {12, 15, 18, 21, 24}
# The mock has no keys, so its "seed phrase" is deliberately not a real one
SEED_WORDS = ("apple", "bridge", "candle", "desert", "engine", "forest", "garden", "harbor")


class MockFault(StrEnum):
    UNAVAILABLE = "unavailable"
    # The request never reached the wallet, but the caller cannot know that
    TIMEOUT_BEFORE_SEND = "timeout_before_send"
    # The money has left, only the answer is lost
    TIMEOUT_AFTER_SEND = "timeout_after_send"


class MockWalletClient:
    """In-memory wallet with a simulated chain for development and tests.

    It follows the same rules as the real wallet: notes, change, confirmations and expiry.
    There is no cryptography inside, it must never be used in production.
    """

    def __init__(
        self,
        *,
        initial_balance_zat: int = 0,
        seconds_per_block: float | None = None,
        state_file: Path | None = None,
    ) -> None:
        self._initial_balance_zat = initial_balance_zat
        self._hasher = PasswordHasher(time_cost=1, memory_cost=8, parallelism=1)
        self._faults: list[MockFault] = []
        self._locked = True
        # Test switch
        self.synced = True
        self.chain = MockChain(seconds_per_block, state_file)

    # Simulation controls

    def mine(self, blocks: int = 1) -> int:
        return self.chain.mine(blocks)

    def deposit(self, amount_zat: int, memo: str | None = None) -> str:
        """Simulate an incoming payment, it needs 10 blocks to become spendable."""
        self._require_account()
        txid = secrets.token_hex(32)
        self.chain.state.notes.append(Note(amount_zat=amount_zat, txid=txid, memo=memo))
        self.chain.save()
        return txid

    def fail_next(self, fault: MockFault) -> None:
        self._faults.append(fault)

    # WalletClient

    async def get_status(self) -> WalletStatus:
        await self._enter()
        state = self.chain.state
        return WalletStatus(
            network="testnet",
            connected=True,
            initialized=state.account_id is not None,
            account_id=state.account_id,
            seed_confirmed=state.account_id is not None and state.unconfirmed_seed is None,
            locked=self._locked,
            synced=self.synced,
            chain_height=state.height,
            scanned_height=state.height if self.synced else state.height - 100,
        )

    async def create_wallet(self, password: SecretStr) -> CreatedWallet:
        await self._enter()
        words = [secrets.choice(SEED_WORDS) for _ in range(24)]
        account_id = self._initialize(password)
        self.chain.state.unconfirmed_seed = words
        self.chain.save()
        return CreatedWallet(
            account_id=account_id,
            seed_phrase=SecretStr(" ".join(words)),
            birthday_height=self.chain.state.height,
        )

    async def confirm_seed(self, words: dict[int, SecretStr]) -> None:
        await self._enter()
        self._require_account()
        seed = self.chain.state.unconfirmed_seed
        if seed is None:
            return
        if not words or any(
            not 1 <= position <= len(seed) or seed[position - 1] != word.get_secret_value()
            for position, word in words.items()
        ):
            raise WrongSeedWordsError
        self.chain.state.unconfirmed_seed = None
        self.chain.save()

    async def import_wallet(
        self, seed_phrase: SecretStr, password: SecretStr, birthday_height: int | None = None
    ) -> ImportedWallet:
        await self._enter()
        if len(seed_phrase.get_secret_value().split()) not in SEED_LENGTHS:
            raise InvalidSeedError
        account_id = self._initialize(password)
        self.chain.save()
        return ImportedWallet(account_id=account_id)

    async def unlock(self, password: SecretStr) -> None:
        await self._enter()
        self._require_account()
        try:
            self._hasher.verify(self.chain.state.password_hash, password.get_secret_value())
        except VerifyMismatchError as exc:
            raise WrongWalletPasswordError from exc
        self._locked = False

    async def lock(self) -> None:
        await self._enter()
        self._locked = True

    async def get_address(self, account_id: str) -> str:
        await self._enter()
        self._require_account(account_id)
        if self.chain.state.unconfirmed_seed is not None:
            raise SeedNotConfirmedError
        return self.chain.state.address

    async def get_balance(self, account_id: str) -> Balance:
        await self._enter()
        self._require_account(account_id)
        spendable = sum_notes(self.chain.spendable_notes())
        total = sum_notes(self.chain.unspent_notes())
        return Balance(spendable_zat=spendable, pending_zat=total - spendable)

    async def validate_address(self, address: str) -> AddressInfo:
        await self._enter()
        return inspect_address(address)

    async def estimate_fee(self, account_id: str, to: str, amount_zat: int) -> int:
        await self._enter()
        self._require_account(account_id)
        self._check_recipient(to)
        _, fee = select_notes(amount_zat, self.chain.spendable_notes())
        return fee

    async def send(self, account_id: str, request: SendRequest) -> SendResult:
        await self._enter()
        if self._take_fault(MockFault.TIMEOUT_BEFORE_SEND):
            raise WalletTimeoutError
        result = self._send(account_id, request)
        if self._take_fault(MockFault.TIMEOUT_AFTER_SEND):
            raise WalletTimeoutError
        return result

    async def get_send_by_key(self, idempotency_key: str) -> SendResult | None:
        await self._enter()
        self._require_account()
        return self.chain.get_send_result(idempotency_key)

    async def list_incoming(self, account_id: str, since_height: int = 0) -> list[IncomingPayment]:
        await self._enter()
        self._require_account(account_id)
        return [
            IncomingPayment(
                txid=note.txid, amount_zat=note.amount_zat, memo=note.memo, height=note.height
            )
            for note in self.chain.state.notes
            if not note.trusted and (note.height is None or note.height >= since_height)
        ]

    async def get_sent_memo(self, txid: str) -> str | None:
        await self._enter()
        transaction = self.chain.state.transactions.get(txid)
        return transaction.memo if transaction else None

    # Internals

    async def _enter(self) -> None:
        # Yield to the event loop like a real network call, so races are visible in tests
        await asyncio.sleep(0)
        if self._take_fault(MockFault.UNAVAILABLE):
            raise WalletUnavailableError
        self.chain.mine_elapsed_blocks()

    def _take_fault(self, fault: MockFault) -> bool:
        if self._faults and self._faults[0] is fault:
            self._faults.pop(0)
            return True
        return False

    def _initialize(self, password: SecretStr) -> str:
        state = self.chain.state
        if state.account_id is not None and state.unconfirmed_seed is None:
            raise WalletAlreadyExistsError
        state.unconfirmed_seed = None
        state.notes = []
        state.account_id = secrets.token_hex(16)
        state.address = random_address()
        state.password_hash = self._hasher.hash(password.get_secret_value())
        self._locked = False
        if self._initial_balance_zat:
            # Old enough to be spendable immediately
            state.notes.append(
                Note(
                    amount_zat=self._initial_balance_zat,
                    txid=secrets.token_hex(32),
                    height=state.height - UNTRUSTED_CONFIRMATIONS,
                )
            )
        return state.account_id

    def _require_account(self, account_id: str | None = None) -> None:
        if self.chain.state.account_id is None:
            raise WalletNotInitializedError
        if account_id is not None and account_id != self.chain.state.account_id:
            raise AccountNotFoundError

    def _check_recipient(self, address: str) -> None:
        info = inspect_address(address)
        if not info.valid or info.network != "testnet" or not info.has_orchard:
            raise InvalidRecipientError

    def _send(self, account_id: str, request: SendRequest) -> SendResult:
        self._require_account(account_id)
        existing = self._find_existing(request)
        if existing and existing.state is not SendState.EXPIRED:
            return existing

        self._check_recipient(request.to)
        if self.chain.state.unconfirmed_seed is not None:
            raise SeedNotConfirmedError
        if self._locked:
            raise WalletLockedError
        if not self.synced:
            raise WalletSyncingError

        # A refusal above or below this line leaves no record, the key stays free
        inputs, fee = select_notes(request.amount_zat, self.chain.spendable_notes())
        change = sum_notes(inputs) - request.amount_zat - fee
        if change < 0:
            notes, full_fee = select_notes(request.amount_zat, self.chain.unspent_notes())
            if sum_notes(notes) >= request.amount_zat + full_fee:
                raise FundsPendingError
            raise InsufficientFundsError

        result = self.chain.add_transaction(request, inputs, change)
        logger.info(
            "Mock transaction created",
            extra={"txid": result.txid, "payment": request.idempotency_key},
        )
        return result

    def _find_existing(self, request: SendRequest) -> SendResult | None:
        """The same key with other data is an error, never a second payment."""
        send = self.chain.state.sends.get(request.idempotency_key)
        if send is None:
            return None
        if (send.to, send.amount_zat, send.memo) != (request.to, request.amount_zat, request.memo):
            raise IdempotencyConflictError
        return self.chain.get_send_result(request.idempotency_key)
