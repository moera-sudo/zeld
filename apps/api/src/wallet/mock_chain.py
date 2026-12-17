# SPDX-License-Identifier: AGPL-3.0-or-later
# Simulated blockchain of the mock wallet: notes, transactions, blocks and expiry.
import secrets
import time
from pathlib import Path

from pydantic import BaseModel

from src.wallet.constants import SendState
from src.wallet.schemas import AddressInfo, SendRequest, SendResult

# Testnet rules after NU7: ZIP 2009 fee, ZIP 218 expiry, ZIP 315 confirmations
FEE_PER_ACTION_ZAT = 1_000
MIN_ACTIONS = 2
EXPIRY_DELTA = 120
EXPIRY_SAFETY_BLOCKS = 10
UNTRUSTED_CONFIRMATIONS = 10
TRUSTED_CONFIRMATIONS = 3

START_HEIGHT = 4_750_000
BECH32_CHARS = "qpzry9x8gf2tvdw0s3jn54khce6mua7l"


class Note(BaseModel):
    amount_zat: int
    txid: str
    # Empty until the transaction is mined
    height: int | None = None
    trusted: bool = False
    spent_by: str | None = None
    memo: str | None = None


class Transaction(BaseModel):
    txid: str
    memo: str
    broadcast_height: int
    mined_height: int | None = None
    expired: bool = False

    @property
    def expiry_height(self) -> int:
        return self.broadcast_height + EXPIRY_DELTA


class Send(BaseModel):
    to: str
    amount_zat: int
    memo: str
    attempts: list[str]


class State(BaseModel):
    """Everything the mock remembers, saved as JSON when a state file is set."""

    height: int = START_HEIGHT
    last_block_at: float = 0
    account_id: str | None = None
    address: str = ""
    password_hash: str = ""
    # Erased right after the confirmation
    unconfirmed_seed: list[str] | None = None
    notes: list[Note] = []
    transactions: dict[str, Transaction] = {}
    sends: dict[str, Send] = {}


class MockChain:
    """It follows the rules of the real network, but there is no cryptography inside."""

    def __init__(self, seconds_per_block: float | None, state_file: Path | None) -> None:
        # None means that blocks appear only through mine()
        self.seconds_per_block = seconds_per_block
        self.state_file = state_file
        # Test switch: transactions stay in the mempool until they expire
        self.mining_paused = False
        self.state = self._load()

    def mine(self, blocks: int = 1) -> int:
        """Add blocks and return the new height."""
        state = self.state
        first_new_height = state.height + 1
        state.height += blocks
        for transaction in state.transactions.values():
            self._settle(transaction, first_new_height)
        for note in state.notes:
            if note.height is None and note.txid not in state.transactions:
                note.height = first_new_height
        self.save()
        return state.height

    def mine_elapsed_blocks(self) -> None:
        """Add the blocks that would have appeared since the last call."""
        if not self.seconds_per_block:
            return
        elapsed = time.time() - self.state.last_block_at
        if blocks := int(elapsed / self.seconds_per_block):
            self.state.last_block_at += blocks * self.seconds_per_block
            self.mine(blocks)

    def add_transaction(
        self, request: SendRequest, inputs: list[Note], change_zat: int
    ) -> SendResult:
        """Spend the notes and remember the payment under its key."""
        transaction = Transaction(
            txid=secrets.token_hex(32), memo=request.memo, broadcast_height=self.state.height
        )
        for note in inputs:
            note.spent_by = transaction.txid
        if change_zat:
            change = Note(amount_zat=change_zat, txid=transaction.txid, trusted=True)
            self.state.notes.append(change)
        self.state.transactions[transaction.txid] = transaction
        new_send = Send(
            to=request.to, amount_zat=request.amount_zat, memo=request.memo, attempts=[]
        )
        send = self.state.sends.setdefault(request.idempotency_key, new_send)
        send.attempts.append(transaction.txid)
        self.save()
        return self._build_result(request.idempotency_key, send)

    def get_send_result(self, key: str) -> SendResult | None:
        send = self.state.sends.get(key)
        return self._build_result(key, send) if send else None

    def unspent_notes(self) -> list[Note]:
        return [note for note in self.state.notes if note.spent_by is None]

    def spendable_notes(self) -> list[Note]:
        return [note for note in self.unspent_notes() if self._has_confirmations(note)]

    def save(self) -> None:
        if not self.state_file:
            return
        temporary = self.state_file.with_suffix(".tmp")
        temporary.write_text(self.state.model_dump_json())
        temporary.replace(self.state_file)

    def _load(self) -> State:
        if self.state_file and self.state_file.exists():
            return State.model_validate_json(self.state_file.read_text())
        return State(last_block_at=time.time())

    def _build_result(self, key: str, send: Send) -> SendResult:
        transaction = self.state.transactions[send.attempts[-1]]
        state = SendState.BROADCAST
        confirmations = 0
        if transaction.mined_height is not None:
            state = SendState.MINED
            confirmations = self.state.height - transaction.mined_height + 1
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

    def _has_confirmations(self, note: Note) -> bool:
        if note.height is None:
            return False
        needed = TRUSTED_CONFIRMATIONS if note.trusted else UNTRUSTED_CONFIRMATIONS
        return self.state.height - note.height + 1 >= needed

    def _settle(self, transaction: Transaction, first_new_height: int) -> None:
        """Mine a waiting transaction, or cancel it after the expiry height."""
        if transaction.mined_height is not None or transaction.expired:
            return
        if not self.mining_paused and first_new_height <= transaction.expiry_height:
            transaction.mined_height = first_new_height
            for note in self.state.notes:
                if note.txid == transaction.txid:
                    note.height = first_new_height
        elif self.state.height > transaction.expiry_height + EXPIRY_SAFETY_BLOCKS:
            transaction.expired = True
            # The change never existed and the spent money is available again
            self.state.notes = [n for n in self.state.notes if n.txid != transaction.txid]
            for note in self.state.notes:
                if note.spent_by == transaction.txid:
                    note.spent_by = None


def select_notes(amount_zat: int, notes: list[Note]) -> tuple[list[Note], int]:
    """Take the largest notes first, return them and the fee. The sum may be not enough."""
    selected: list[Note] = []
    fee = FEE_PER_ACTION_ZAT * MIN_ACTIONS
    for note in sorted(notes, key=lambda item: item.amount_zat, reverse=True):
        if sum_notes(selected) >= amount_zat + fee:
            break
        selected.append(note)
        fee = FEE_PER_ACTION_ZAT * max(MIN_ACTIONS, len(selected))
    return selected, fee


def sum_notes(notes: list[Note]) -> int:
    return sum(note.amount_zat for note in notes)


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
