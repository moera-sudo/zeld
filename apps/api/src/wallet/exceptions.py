# SPDX-License-Identifier: AGPL-3.0-or-later
from http import HTTPStatus
from typing import ClassVar

from src.core.exceptions import AppError


class WalletError(AppError):
    """Base class of wallet errors.

    `outcome_unknown` is the key property for payouts. False means the wallet has definitely not
    created a transaction. True means it may have, so the caller must ask `get_send_by_key`.
    """

    status_code = HTTPStatus.BAD_GATEWAY
    code = "wallet_error"
    message = "Wallet error"
    outcome_unknown: ClassVar[bool] = False


class WalletUnavailableError(WalletError):
    status_code = HTTPStatus.SERVICE_UNAVAILABLE
    code = "wallet_unavailable"
    message = "Wallet service is not reachable"


class WalletTimeoutError(WalletError):
    status_code = HTTPStatus.GATEWAY_TIMEOUT
    code = "wallet_timeout"
    message = "Wallet service did not answer in time"
    outcome_unknown = True


class WalletProtocolError(WalletError):
    code = "wallet_protocol_error"
    message = "Wallet service returned an unexpected answer"
    outcome_unknown = True


class WalletNotInitializedError(WalletError):
    status_code = HTTPStatus.CONFLICT
    code = "wallet_not_initialized"
    message = "The wallet has not been created yet"


class WalletAlreadyExistsError(WalletError):
    status_code = HTTPStatus.CONFLICT
    code = "wallet_already_exists"
    message = "The wallet already exists"


class SeedNotConfirmedError(WalletError):
    status_code = HTTPStatus.CONFLICT
    code = "seed_not_confirmed"
    message = "The seed phrase has not been confirmed yet"


class WrongSeedWordsError(WalletError):
    status_code = HTTPStatus.UNPROCESSABLE_ENTITY
    code = "wrong_seed_words"
    message = "The words do not match the seed phrase"


class InvalidSeedError(WalletError):
    status_code = HTTPStatus.UNPROCESSABLE_ENTITY
    code = "invalid_seed"
    message = "The seed phrase is not valid"


class WrongWalletPasswordError(WalletError):
    status_code = HTTPStatus.FORBIDDEN
    code = "wrong_wallet_password"
    message = "Wrong wallet password"


class WalletLockedError(WalletError):
    status_code = HTTPStatus.LOCKED
    code = "wallet_locked"
    message = "The wallet is locked, enter the wallet password"


class WalletSyncingError(WalletError):
    status_code = HTTPStatus.SERVICE_UNAVAILABLE
    code = "wallet_syncing"
    message = "The wallet is still synchronizing"


class AccountNotFoundError(WalletError):
    status_code = HTTPStatus.NOT_FOUND
    code = "wallet_account_not_found"
    message = "The wallet account does not exist"


class InvalidRecipientError(WalletError):
    status_code = HTTPStatus.UNPROCESSABLE_ENTITY
    code = "invalid_recipient"
    message = "The recipient must be a testnet Unified Address with an Orchard receiver"


class InsufficientFundsError(WalletError):
    status_code = HTTPStatus.CONFLICT
    code = "insufficient_funds"
    message = "Not enough money in the account"


class FundsPendingError(WalletError):
    status_code = HTTPStatus.CONFLICT
    code = "funds_pending"
    message = "There is enough money, but part of it waits for confirmations"


class IdempotencyConflictError(WalletError):
    status_code = HTTPStatus.CONFLICT
    code = "idempotency_conflict"
    message = "This key was already used for a different payment"


def _subclasses(cls: type[WalletError]) -> list[type[WalletError]]:
    return [item for child in cls.__subclasses__() for item in (child, *_subclasses(child))]


# Errors that zeld-wallet reports by code, used to restore them on the API side
WALLET_ERRORS: dict[str, type[WalletError]] = {
    error.code: error for error in _subclasses(WalletError)
}
