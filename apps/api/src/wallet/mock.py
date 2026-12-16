# SPDX-License-Identifier: AGPL-3.0-or-later
import asyncio
import logging
import secrets
import time
from enum import StrEnum
from pathlib import Path

from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError
from pydantic import BaseModel, SecretStr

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

# Testnet rules after NU7: ZIP 2009 fee, ZIP 218 expiry, ZIP 315 confirmations
FEE_PER_ACTION_ZAT = 1_000
MIN_ACTIONS = 2
EXPIRY_DELTA = 120
EXPIRY_SAFETY_BLOCKS = 10
UNTRUSTED_CONFIRMATIONS = 10
TRUSTED_CONFIRMATIONS = 3

START_HEIGHT = 4_750_000
SEED_LENGTHS = {12, 15, 18, 21, 24}
BECH32_CHARS = "qpzry9x8gf2tvdw0s3jn54khce6mua7l"
# The mock has no keys, so its "seed phrase" is deliberately not a real one
SEED_WORDS = ("apple", "bridge", "candle", "desert", "engine", "forest", "garden", "harbor")


class MockFault(StrEnum):
    UNAVAILABLE = "unavailable"
    # The request never reached the wallet, but the caller cannot know that
    TIMEOUT_BEFORE_SEND = "timeout_before_send"
    # The money has left, only the answer is lost
    TIMEOUT_AFTER_SEND = "timeout_after_send"


class _Note(BaseModel):
    amount_zat: int
    txid: str
    # Empty until the transaction is mined
    height: int | None = None
    trusted: bool = False
    spent_by: str | None = None
    memo: str | None = None


class _Transaction(BaseModel):
    txid: str
    memo: str
    broadcast_height: int
    mined_height: int | None = None
    expired: bool = False

    @property
    def expiry_height(self) -> int:
        return self.broadcast_height + EXPIRY_DELTA


class _Send(BaseModel):
    to: str
    amount_zat: int
    memo: str
    attempts: list[str]


class _State(BaseModel):
    height: int = START_HEIGHT
    last_block_at: float = 0
    account_id: str | None = None
    address: str = ""
    password_hash: str = ""
    # Erased right after the confirmation
    unconfirmed_seed: list[str] | None = None
    notes: list[_Note] = []
    transactions: dict[str, _Transaction] = {}
    sends: dict[str, _Send] = {}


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
        # None means that blocks appear only through mine()
        self._seconds_per_block = seconds_per_block
        self._state_file = state_file
        self._hasher = PasswordHasher(time_cost=1, memory_cost=8, parallelism=1)
        self._faults: list[MockFault] = []
        self._locked = True
        # Test switches
        self.synced = True
        self.mining_paused = False
        self._state = self._load()

    # Simulation controls

    def mine(self, blocks: int = 1) -> int:
        """Add blocks to the simulated chain and return the new height."""
        state = self._state
        first_new_height = state.height + 1
        state.height += blocks
        for transaction in state.transactions.values():
            self._settle(transaction, first_new_height)
        for note in state.notes:
            if note.height is None and note.txid not in state.transactions:
                note.height = first_new_height
        self._save()
        return state.height

    def deposit(self, amount_zat: int, memo: str | None = None) -> str:
        """Simulate an incoming payment, it needs 10 blocks to become spendable."""
        self._require_account()
        txid = secrets.token_hex(32)
        self._state.notes.append(_Note(amount_zat=amount_zat, txid=txid, memo=memo))
        self._save()
        return txid

    def fail_next(self, fault: MockFault) -> None:
        self._faults.append(fault)

    # WalletClient

    async def get_status(self) -> WalletStatus:
        await self._enter()
        state = self._state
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
        self._state.unconfirmed_seed = words
        self._save()
        return CreatedWallet(
            account_id=account_id,
            seed_phrase=SecretStr(" ".join(words)),
            birthday_height=self._state.height,
        )

    async def confirm_seed(self, words: dict[int, SecretStr]) -> None:
        await self._enter()
        self._require_account()
        seed = self._state.unconfirmed_seed
        if seed is None:
            return
        if not words or any(
            not 1 <= position <= len(seed) or seed[position - 1] != word.get_secret_value()
            for position, word in words.items()
        ):
            raise WrongSeedWordsError
        self._state.unconfirmed_seed = None
        self._save()

    async def import_wallet(
        self, seed_phrase: SecretStr, password: SecretStr, birthday_height: int | None = None
    ) -> ImportedWallet:
        await self._enter()
        if len(seed_phrase.get_secret_value().split()) not in SEED_LENGTHS:
            raise InvalidSeedError
        account_id = self._initialize(password)
        self._save()
        return ImportedWallet(account_id=account_id)

    async def unlock(self, password: SecretStr) -> None:
        await self._enter()
        self._require_account()
        try:
            self._hasher.verify(self._state.password_hash, password.get_secret_value())
        except VerifyMismatchError as exc:
            raise WrongWalletPasswordError from exc
        self._locked = False

    async def lock(self) -> None:
        await self._enter()
        self._locked = True

    async def get_address(self, account_id: str) -> str:
        await self._enter()
        self._require_account(account_id)
        if self._state.unconfirmed_seed is not None:
            raise SeedNotConfirmedError
        return self._state.address

    async def get_balance(self, account_id: str) -> Balance:
        await self._enter()
        self._require_account(account_id)
        unspent = [note for note in self._state.notes if note.spent_by is None]
        spendable = sum(note.amount_zat for note in unspent if self._is_spendable(note))
        total = sum(note.amount_zat for note in unspent)
        return Balance(spendable_zat=spendable, pending_zat=total - spendable)

    async def validate_address(self, address: str) -> AddressInfo:
        await self._enter()
        return inspect_address(address)

    async def estimate_fee(self, account_id: str, to: str, amount_zat: int) -> int:
        await self._enter()
        self._require_account(account_id)
        self._check_recipient(to)
        _, fee = self._select(amount_zat, self._spendable_notes())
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
        send = self._state.sends.get(idempotency_key)
        return self._result(idempotency_key, send) if send else None

    async def list_incoming(self, account_id: str, since_height: int = 0) -> list[IncomingPayment]:
        await self._enter()
        self._require_account(account_id)
        return [
            IncomingPayment(
                txid=note.txid, amount_zat=note.amount_zat, memo=note.memo, height=note.height
            )
            for note in self._state.notes
            if not note.trusted and (note.height is None or note.height >= since_height)
        ]

    async def get_sent_memo(self, txid: str) -> str | None:
        await self._enter()
        transaction = self._state.transactions.get(txid)
        return transaction.memo if transaction else None

    # Internals

    async def _enter(self) -> None:
        # Yield to the event loop like a real network call, so races are visible in tests
        await asyncio.sleep(0)
        if self._take_fault(MockFault.UNAVAILABLE):
            raise WalletUnavailableError
        if self._seconds_per_block:
            elapsed = time.time() - self._state.last_block_at
            if blocks := int(elapsed / self._seconds_per_block):
                self._state.last_block_at += blocks * self._seconds_per_block
                self.mine(blocks)

    def _take_fault(self, fault: MockFault) -> bool:
        if self._faults and self._faults[0] is fault:
            self._faults.pop(0)
            return True
        return False

    def _initialize(self, password: SecretStr) -> str:
        state = self._state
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
                _Note(
                    amount_zat=self._initial_balance_zat,
                    txid=secrets.token_hex(32),
                    height=state.height - UNTRUSTED_CONFIRMATIONS,
                )
            )
        return state.account_id

    def _require_account(self, account_id: str | None = None) -> None:
        if self._state.account_id is None:
            raise WalletNotInitializedError
        if account_id is not None and account_id != self._state.account_id:
            raise AccountNotFoundError

    def _check_recipient(self, address: str) -> None:
        info = inspect_address(address)
        if not info.valid or info.network != "testnet" or not info.has_orchard:
            raise InvalidRecipientError

    def _send(self, account_id: str, request: SendRequest) -> SendResult:
        key = request.idempotency_key
        self._require_account(account_id)
        existing = self._state.sends.get(key)
        if existing:
            if (existing.to, existing.amount_zat, existing.memo) != (
                request.to,
                request.amount_zat,
                request.memo,
            ):
                raise IdempotencyConflictError
            result = self._result(key, existing)
            if result.state is not SendState.EXPIRED:
                return result

        self._check_recipient(request.to)
        if self._state.unconfirmed_seed is not None:
            raise SeedNotConfirmedError
        if self._locked:
            raise WalletLockedError
        if not self.synced:
            raise WalletSyncingError

        # A refusal above or below this line leaves no record, the key stays free
        inputs, fee = self._select(request.amount_zat, self._spendable_notes())
        change = sum(note.amount_zat for note in inputs) - request.amount_zat - fee
        if change < 0:
            unspent = [note for note in self._state.notes if note.spent_by is None]
            notes, full_fee = self._select(request.amount_zat, unspent)
            if sum(note.amount_zat for note in notes) >= request.amount_zat + full_fee:
                raise FundsPendingError
            raise InsufficientFundsError

        txid = secrets.token_hex(32)
        for note in inputs:
            note.spent_by = txid
        if change:
            self._state.notes.append(_Note(amount_zat=change, txid=txid, trusted=True))
        self._state.transactions[txid] = _Transaction(
            txid=txid, memo=request.memo, broadcast_height=self._state.height
        )
        send = existing or _Send(
            to=request.to, amount_zat=request.amount_zat, memo=request.memo, attempts=[]
        )
        send.attempts.append(txid)
        self._state.sends[key] = send
        self._save()
        logger.info("Mock transaction created", extra={"txid": txid, "payment": key})
        return self._result(key, send)

    def _settle(self, transaction: _Transaction, first_new_height: int) -> None:
        if transaction.mined_height is not None or transaction.expired:
            return
        if not self.mining_paused and first_new_height <= transaction.expiry_height:
            transaction.mined_height = first_new_height
            for note in self._state.notes:
                if note.txid == transaction.txid:
                    note.height = first_new_height
        elif self._state.height > transaction.expiry_height + EXPIRY_SAFETY_BLOCKS:
            transaction.expired = True
            # The change never existed and the spent money is available again
            self._state.notes = [n for n in self._state.notes if n.txid != transaction.txid]
            for note in self._state.notes:
                if note.spent_by == transaction.txid:
                    note.spent_by = None

    def _result(self, key: str, send: _Send) -> SendResult:
        transaction = self._state.transactions[send.attempts[-1]]
        state = SendState.BROADCAST
        confirmations = 0
        if transaction.mined_height is not None:
            state = SendState.MINED
            confirmations = self._state.height - transaction.mined_height + 1
        elif transaction.expired:
            state = SendState.EXPIRED
        return SendResult(
            idempotency_key=key,
            state=state,
            txid=transaction.txid,
            confirmations=confirmations,
            expiry_height=transaction.expiry_height,
            attempt=len(send.attempts),
        )

    def _is_spendable(self, note: _Note) -> bool:
        if note.spent_by is not None or note.height is None:
            return False
        needed = TRUSTED_CONFIRMATIONS if note.trusted else UNTRUSTED_CONFIRMATIONS
        return self._state.height - note.height + 1 >= needed

    def _spendable_notes(self) -> list[_Note]:
        return [note for note in self._state.notes if self._is_spendable(note)]

    @staticmethod
    def _select(amount_zat: int, notes: list[_Note]) -> tuple[list[_Note], int]:
        """Take the largest notes first. The caller checks that the selected sum is enough."""
        selected: list[_Note] = []
        fee = FEE_PER_ACTION_ZAT * MIN_ACTIONS
        for note in sorted(notes, key=lambda item: item.amount_zat, reverse=True):
            if sum(item.amount_zat for item in selected) >= amount_zat + fee:
                break
            selected.append(note)
            fee = FEE_PER_ACTION_ZAT * max(MIN_ACTIONS, len(selected))
        return selected, fee

    def _load(self) -> _State:
        if self._state_file and self._state_file.exists():
            return _State.model_validate_json(self._state_file.read_text())
        return _State(last_block_at=time.time())

    def _save(self) -> None:
        if not self._state_file:
            return
        temporary = self._state_file.with_suffix(".tmp")
        temporary.write_text(self._state.model_dump_json())
        temporary.replace(self._state_file)


def random_address() -> str:
    return "utest1" + "".join(secrets.choice(BECH32_CHARS) for _ in range(141))


def inspect_address(address: str) -> AddressInfo:
    """Recognize an address by its prefix only. Checksums are verified by the real wallet."""
    prefixes = {
        "utest1": ("testnet", True),
        "ztestsapling1": ("testnet", False),
        "tm": ("testnet", False),
        "u1": ("mainnet", True),
        "zs1": ("mainnet", False),
        "t1": ("mainnet", False),
    }
    for prefix, (network, has_orchard) in prefixes.items():
        body = address.removeprefix(prefix)
        if body != address and body.isalnum() and len(body) >= 30:
            return AddressInfo(valid=True, network=network, has_orchard=has_orchard)
    return AddressInfo(valid=False)
