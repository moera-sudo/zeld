// SPDX-License-Identifier: AGPL-3.0-or-later
// Errors of the service. The codes are part of the contract, see OVERVIEW.md, "Wallet service".
use axum::{
    Json,
    http::StatusCode,
    response::{IntoResponse, Response},
};
use serde_json::json;
use tracing::error;

pub type Result<T> = std::result::Result<T, WalletError>;

#[derive(Debug, thiserror::Error)]
pub enum WalletError {
    #[error("Wrong or missing token")]
    Unauthorized,
    #[error("The Zcash network is not reachable")]
    NetworkUnavailable,
    #[error("The wallet has not been created yet")]
    NotInitialized,
    #[error("The wallet already exists")]
    AlreadyExists,
    #[error("The seed phrase has not been confirmed yet")]
    SeedNotConfirmed,
    #[error("The words do not match the seed phrase")]
    WrongSeedWords,
    #[error("The seed phrase is not valid")]
    InvalidSeed,
    #[error("Wrong wallet password")]
    WrongPassword,
    #[error("The wallet is locked, enter the wallet password")]
    Locked,
    #[error("The wallet is still synchronizing")]
    Syncing,
    #[error("The wallet account does not exist")]
    AccountNotFound,
    #[error("The recipient must be a testnet Unified Address with an Orchard receiver")]
    InvalidRecipient,
    #[error("The amount or the memo is not valid")]
    InvalidPayment,
    #[error("Not enough money in the account")]
    InsufficientFunds,
    #[error("There is enough money, but part of it waits for confirmations")]
    FundsPending,
    #[error("This key was already used for a different payment")]
    IdempotencyConflict,
    /// The text goes to the log only. It must not contain amounts, addresses or memos
    #[error("Internal wallet error")]
    Internal(String),
}

impl WalletError {
    pub fn internal(context: &str, cause: impl std::fmt::Display) -> Self {
        Self::Internal(format!("{context}: {cause}"))
    }

    fn status_and_code(&self) -> (StatusCode, &'static str) {
        match self {
            Self::Unauthorized => (StatusCode::UNAUTHORIZED, "unauthorized"),
            Self::NetworkUnavailable => (StatusCode::SERVICE_UNAVAILABLE, "wallet_unavailable"),
            Self::NotInitialized => (StatusCode::CONFLICT, "wallet_not_initialized"),
            Self::AlreadyExists => (StatusCode::CONFLICT, "wallet_already_exists"),
            Self::SeedNotConfirmed => (StatusCode::CONFLICT, "seed_not_confirmed"),
            Self::WrongSeedWords => (StatusCode::UNPROCESSABLE_ENTITY, "wrong_seed_words"),
            Self::InvalidSeed => (StatusCode::UNPROCESSABLE_ENTITY, "invalid_seed"),
            Self::WrongPassword => (StatusCode::FORBIDDEN, "wrong_wallet_password"),
            Self::Locked => (StatusCode::LOCKED, "wallet_locked"),
            Self::Syncing => (StatusCode::SERVICE_UNAVAILABLE, "wallet_syncing"),
            Self::AccountNotFound => (StatusCode::NOT_FOUND, "wallet_account_not_found"),
            Self::InvalidRecipient => (StatusCode::UNPROCESSABLE_ENTITY, "invalid_recipient"),
            Self::InvalidPayment => (StatusCode::UNPROCESSABLE_ENTITY, "invalid_payment"),
            Self::InsufficientFunds => (StatusCode::CONFLICT, "insufficient_funds"),
            Self::FundsPending => (StatusCode::CONFLICT, "funds_pending"),
            Self::IdempotencyConflict => (StatusCode::CONFLICT, "idempotency_conflict"),
            // The API treats an unknown code as an unknown outcome, which is the safe choice
            Self::Internal(_) => (StatusCode::INTERNAL_SERVER_ERROR, "internal_error"),
        }
    }
}

impl From<rusqlite::Error> for WalletError {
    fn from(cause: rusqlite::Error) -> Self {
        Self::internal("database", cause)
    }
}

impl IntoResponse for WalletError {
    fn into_response(self) -> Response {
        if let Self::Internal(details) = &self {
            error!("{details}");
        }
        let (status, code) = self.status_and_code();
        (status, Json(json!({"code": code, "message": self.to_string()}))).into_response()
    }
}
