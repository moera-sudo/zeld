// SPDX-License-Identifier: AGPL-3.0-or-later
// HTTP interface for the API service. The contract is described in OVERVIEW.md, "Wallet service".
use std::{collections::HashMap, sync::Arc};

use axum::{
    Json, Router,
    extract::{Path, Query, Request, State},
    http::{StatusCode, header::AUTHORIZATION},
    middleware::{Next, from_fn_with_state},
    response::Response,
    routing::{get, post},
};
use secrecy::{ExposeSecret, SecretString};
use serde::Deserialize;
use serde_json::{Value, json};

use crate::{
    address::{self, AddressInfo},
    error::{Result, WalletError},
    payment::{self, Payments, SendRequest, SendResult},
    proposal,
    wallet::{Status, Wallet},
};

type App = State<Arc<Wallet>>;

#[derive(Deserialize)]
struct Password {
    password: SecretString,
}

#[derive(Deserialize)]
struct Words {
    words: HashMap<usize, SecretString>,
}

#[derive(Deserialize)]
struct Import {
    seed_phrase: SecretString,
    password: SecretString,
    birthday_height: Option<u32>,
}

#[derive(Deserialize)]
struct Since {
    #[serde(default)]
    since_height: u32,
}

#[derive(Deserialize)]
struct FeeRequest {
    to: String,
    amount_zat: u64,
}

#[derive(Deserialize)]
struct Key {
    idempotency_key: String,
}

#[derive(Deserialize)]
struct AddressBody {
    address: String,
}

pub fn router(wallet: Arc<Wallet>) -> Router {
    Router::new()
        .route("/v1/status", get(status))
        .route("/v1/wallet", post(create))
        .route("/v1/wallet/confirm-seed", post(confirm_seed))
        .route("/v1/wallet/import", post(import))
        .route("/v1/wallet/unlock", post(unlock))
        .route("/v1/wallet/lock", post(lock))
        .route("/v1/accounts/{account}/address", get(own_address))
        .route("/v1/accounts/{account}/balance", get(balance))
        .route("/v1/accounts/{account}/incoming", get(incoming))
        .route("/v1/accounts/{account}/fee", post(fee))
        .route("/v1/accounts/{account}/sends", post(send_money))
        .route("/v1/sends", get(send_by_key))
        .route("/v1/transactions/{txid}/memo", get(sent_memo))
        .route("/v1/addresses/validate", post(validate_address))
        .layer(from_fn_with_state(wallet.clone(), require_token))
        .with_state(wallet)
}

async fn require_token(State(wallet): App, request: Request, next: Next) -> Result<Response> {
    let header = request.headers().get(AUTHORIZATION).and_then(|value| value.to_str().ok());
    let token = header.and_then(|value| value.strip_prefix("Bearer ")).unwrap_or_default();
    if !is_same(token, wallet.config.token.expose_secret()) {
        return Err(WalletError::Unauthorized);
    }
    Ok(next.run(request).await)
}

/// The time does not depend on how many characters match.
fn is_same(left: &str, right: &str) -> bool {
    let differences = left.bytes().zip(right.bytes()).fold(0, |sum, (a, b)| sum | (a ^ b));
    left.len() == right.len() && differences == 0
}

async fn status(State(wallet): App) -> Result<Json<Status>> {
    Ok(Json(wallet.status()?))
}

async fn create(State(wallet): App, Json(body): Json<Password>) -> Result<Json<Value>> {
    let (created, phrase) = wallet.create(body.password).await?;
    Ok(Json(json!({
        "account_id": created.account_id,
        "seed_phrase": phrase.expose_secret(),
        "birthday_height": created.birthday_height,
    })))
}

async fn confirm_seed(State(wallet): App, Json(body): Json<Words>) -> Result<StatusCode> {
    wallet.confirm_seed(&body.words).await?;
    Ok(StatusCode::NO_CONTENT)
}

async fn import(State(wallet): App, Json(body): Json<Import>) -> Result<Json<Value>> {
    let imported = wallet.import(body.seed_phrase, body.password, body.birthday_height).await?;
    Ok(Json(json!({"account_id": imported.account_id})))
}

async fn unlock(State(wallet): App, Json(body): Json<Password>) -> Result<StatusCode> {
    wallet.unlock(&body.password)?;
    Ok(StatusCode::NO_CONTENT)
}

async fn lock(State(wallet): App) -> StatusCode {
    wallet.lock();
    StatusCode::NO_CONTENT
}

async fn own_address(State(wallet): App, Path(account): Path<String>) -> Result<Json<Value>> {
    Ok(Json(json!({"address": wallet.address(&account)?})))
}

async fn balance(State(wallet): App, Path(account): Path<String>) -> Result<Json<Value>> {
    let balance = wallet.balance(&account)?;
    Ok(Json(json!({
        "spendable_zat": balance.spendable_zat,
        "pending_zat": balance.pending_zat,
    })))
}

async fn incoming(
    State(wallet): App,
    Path(account): Path<String>,
    Query(query): Query<Since>,
) -> Result<Json<Vec<Value>>> {
    let incoming = wallet.incoming(&account, query.since_height)?;
    let to_json = |payment: crate::chain_db::Incoming| {
        json!({
            "txid": payment.txid.to_string(),
            "amount_zat": payment.amount_zat,
            "memo": payment.memo,
            "height": payment.height,
        })
    };
    Ok(Json(incoming.into_iter().map(to_json).collect()))
}

async fn fee(
    State(wallet): App,
    Path(account): Path<String>,
    Json(body): Json<FeeRequest>,
) -> Result<Json<Value>> {
    let fee = tokio::task::block_in_place(|| {
        proposal::estimate_fee(&wallet, &account, body.to, body.amount_zat)
    })?;
    Ok(Json(json!({"fee_zat": fee})))
}

async fn send_money(
    State(wallet): App,
    Path(account): Path<String>,
    Json(body): Json<SendRequest>,
) -> Result<Json<SendResult>> {
    Ok(Json(payment::send(wallet, &account, body).await?))
}

async fn send_by_key(
    State(wallet): App,
    Query(query): Query<Key>,
) -> Result<Json<Option<SendResult>>> {
    wallet.require_account()?;
    Ok(Json(Payments::of(&wallet).find(&query.idempotency_key)?))
}

async fn sent_memo(State(wallet): App, Path(txid): Path<String>) -> Result<Json<Value>> {
    Ok(Json(json!({"memo": wallet.sent_memo(&txid)?})))
}

async fn validate_address(Json(body): Json<AddressBody>) -> Json<AddressInfo> {
    Json(address::inspect(&body.address))
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn token_must_match_completely() {
        assert!(is_same("secret", "secret"));
        for wrong in ["", "secre", "secrets", "Secret"] {
            assert!(!is_same(wrong, "secret"));
        }
    }
}
