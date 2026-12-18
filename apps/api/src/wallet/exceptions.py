# SPDX-License-Identifier: AGPL-3.0-or-later
from http import HTTPStatus
from typing import ClassVar

from src.exceptions import AppError
from src.problems import Resolution


class WalletError(AppError):
    """Base class of wallet errors.
    resolution = Resolution.CHECK_SERVER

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
    message = "The wallet service does not answer, the server administrator should run zeld status"
    resolution = Resolution.CHECK_SERVER


class WalletTimeoutError(WalletError):
    status_code = HTTPStatus.GATEWAY_TIMEOUT
    code = "wallet_timeout"
    message = "The wallet did not answer in time, try again in a moment"
    outcome_unknown = True
    resolution = Resolution.WAIT


class WalletProtocolError(WalletError):
    code = "wallet_protocol_error"
    message = (
        "The wallet gave an unexpected answer, the server administrator should check zeld logs"
    )
    outcome_unknown = True
    resolution = Resolution.CHECK_SERVER


class WalletNotInitializedError(WalletError):
    status_code = HTTPStatus.CONFLICT
    code = "wallet_not_initialized"
    message = "The wallet has not been created yet"
    resolution = Resolution.ACCOUNTANT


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
    resolution = Resolution.UNLOCK_WALLET


class WalletSyncingError(WalletError):
    status_code = HTTPStatus.SERVICE_UNAVAILABLE
    code = "wallet_syncing"
    message = "The wallet is catching up with the Zcash network, try again in a few minutes"
    resolution = Resolution.WAIT


class AccountNotFoundError(WalletError):
    status_code = HTTPStatus.NOT_FOUND
    code = "wallet_account_not_found"
    message = "The wallet account does not exist"
    resolution = Resolution.CHECK_SERVER


class InvalidRecipientError(WalletError):
    status_code = HTTPStatus.UNPROCESSABLE_ENTITY
    code = "invalid_recipient"
    message = "The recipient must be a testnet Unified Address with an Orchard receiver"
    resolution = Resolution.EMPLOYEE


class InsufficientFundsError(WalletError):
    status_code = HTTPStatus.CONFLICT
    code = "insufficient_funds"
    message = "Not enough money on the company account, top it up"
    resolution = Resolution.TOP_UP


class FundsPendingError(WalletError):
    status_code = HTTPStatus.CONFLICT
    code = "funds_pending"
    message = "There is enough money, but part of it waits for confirmations"
    resolution = Resolution.WAIT


class IdempotencyConflictError(WalletError):
    status_code = HTTPStatus.CONFLICT
    code = "idempotency_conflict"
    message = "This key was already used for a different payment"
    resolution = Resolution.CHECK_SERVER


def _subclasses(cls: type[WalletError]) -> list[type[WalletError]]:
    return [item for child in cls.__subclasses__() for item in (child, *_subclasses(child))]


# Errors that zeld-wallet reports by code, used to restore them on the API side
WALLET_ERRORS: dict[str, type[WalletError]] = {
    error.code: error for error in _subclasses(WalletError)
}
