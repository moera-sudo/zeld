# SPDX-License-Identifier: AGPL-3.0-or-later
from typing import Protocol

from pydantic import SecretStr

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


class WalletClient(Protocol):
    """The only way for the API to reach the wallet. All amounts are in zatoshi.

    Every method may raise WalletUnavailableError, WalletTimeoutError or WalletProtocolError.
    """

    async def get_status(self) -> WalletStatus: ...

    async def create_wallet(self, password: SecretStr) -> CreatedWallet:
        """Create the wallet and leave it unlocked. The seed phrase is returned only once.

        Until the seed phrase is confirmed no address is available, so nothing can be lost and
        a repeated call replaces the wallet. The same is true for `import_wallet`.
        """
        ...

    async def confirm_seed(self, words: dict[int, SecretStr]) -> None:
        """Check the requested words, keys are positions starting from 1."""
        ...

    async def import_wallet(
        self, seed_phrase: SecretStr, password: SecretStr, birthday_height: int | None = None
    ) -> ImportedWallet:
        """Restore a wallet. Without a birthday the whole chain is scanned, which is slow."""
        ...

    async def unlock(self, password: SecretStr) -> None: ...

    async def lock(self) -> None: ...

    async def get_address(self, account_id: str) -> str: ...

    async def get_balance(self, account_id: str) -> Balance: ...

    async def validate_address(self, address: str) -> AddressInfo: ...

    async def estimate_fee(self, account_id: str, to: str, amount_zat: int) -> int:
        """Return the fee of one payment. It works on a locked wallet and with no money."""
        ...

    async def send(self, account_id: str, request: SendRequest) -> SendResult:
        """Send one payment exactly once per idempotency key.

        The same key and data return the existing result. The same key with other data raises
        IdempotencyConflictError. A new transaction replaces the old one only when its state is
        `expired`. After an error with `outcome_unknown` call `get_send_by_key`, or repeat `send`
        with exactly the same data.
        """
        ...

    async def get_send_by_key(self, idempotency_key: str) -> SendResult | None:
        """Return None when the wallet has never accepted this key."""
        ...

    async def list_incoming(
        self, account_id: str, since_height: int = 0
    ) -> list[IncomingPayment]: ...

    async def get_sent_memo(self, txid: str) -> str | None:
        """Read the memo of a sent transaction, None when the wallet does not know it."""
        ...
