// SPDX-License-Identifier: AGPL-3.0-or-later
// The order of steps that makes one idempotency key pay at most once, see docs/wallet-api.md.
use std::sync::{Arc, Mutex, MutexGuard};

use serde::{Deserialize, Serialize};
use tracing::{error, info, warn};
use zcash_protocol::TxId;

use crate::{
    address,
    error::{Result, WalletError},
    network::Connection,
    store::{Attempt, Payment, Store},
    wallet::{Wallet, lock},
};

/// A transaction cannot be mined after its expiry height. The margin protects from reorganizations.
const EXPIRY_MARGIN_BLOCKS: u32 = 10;
const MEMO_MAX_BYTES: usize = 512;
const KEY_MAX_LENGTH: usize = 200;

#[derive(Deserialize)]
pub struct SendRequest {
    to: String,
    amount_zat: u64,
    #[serde(default)]
    memo: String,
    idempotency_key: String,
}

#[derive(Debug, Serialize)]
pub struct SendResult {
    pub idempotency_key: String,
    pub state: SendState,
    pub txid: Option<String>,
    pub confirmations: u32,
    pub expiry_height: Option<u32>,
    pub attempt: u32,
}

#[derive(Clone, Copy, Debug, PartialEq, Serialize)]
#[serde(rename_all = "lowercase")]
pub enum SendState {
    Creating,
    Broadcast,
    Mined,
    Expired,
}

pub struct Progress {
    pub scanned_height: u32,
    pub is_synced: bool,
}

pub struct SignedTransaction {
    pub data: Vec<u8>,
    pub expiry_height: u32,
}

/// What the wallet knows and can do without the network. Tests use a simulated one.
pub trait Ledger {
    /// A payment which is checked and ready to become a transaction
    type Draft;

    /// An error means that a new payment is impossible now, e.g. the wallet is locked.
    fn check_ready(&self) -> Result<()>;
    fn progress(&self) -> Result<Progress>;
    /// A refusal here leaves no trace.
    fn prepare(&self, payment: &Payment) -> Result<Self::Draft>;
    fn create(&self, draft: Self::Draft) -> Result<()>;
    /// Transactions created by this service which pay the amount to someone, newest first.
    fn created_transactions(&self, amount_zat: u64) -> Result<Vec<TxId>>;
    fn signed_transaction(&self, txid: &TxId) -> Result<SignedTransaction>;
    fn mined_height(&self, txid: &TxId) -> Result<Option<u32>>;
}

#[derive(Clone, Copy, Debug, PartialEq)]
pub enum Presence {
    Unknown,
    Waiting,
    Mined,
}

pub trait Network {
    async fn connect(&mut self) -> Result<()>;
    async fn presence(&mut self, txid: &TxId) -> Result<Presence>;
    /// True when the node has accepted the transaction.
    async fn broadcast(&mut self, data: Vec<u8>) -> Result<bool>;
}

/// Entry point of the HTTP API.
pub async fn send(wallet: Arc<Wallet>, account: &str, request: SendRequest) -> Result<SendResult> {
    wallet.find_account(account)?;
    let key = request.idempotency_key;
    let payment = Payment { to: request.to, amount_zat: request.amount_zat, memo: request.memo };
    // A known payment is answered at once, without waiting for synchronization
    if let Some(result) = Payments::of(&wallet).find_active(&key, &payment)? {
        return Ok(result);
    }
    check_request(&key, &payment)?;
    wallet.check_ready()?;

    // A separate task: the payment must be finished even if the client disconnects
    let task = tokio::spawn(async move {
        let _writer = wallet.writer.lock().await;
        let mut network = Connection::new(&wallet.config.lightwalletd_url);
        Payments::of(&wallet).pay(&mut network, &key, &payment).await
    });
    task.await.map_err(|cause| WalletError::internal("payment task", cause))?
}

fn check_request(key: &str, payment: &Payment) -> Result<()> {
    let memo = &payment.memo;
    let is_valid = !key.is_empty()
        && key.chars().count() <= KEY_MAX_LENGTH
        && payment.amount_zat > 0
        && memo.len() <= MEMO_MAX_BYTES
        && !memo.contains('\0');
    if !is_valid {
        return Err(WalletError::InvalidPayment);
    }
    address::require_recipient(&payment.to)
}

pub struct Payments<'a, L> {
    store: &'a Mutex<Store>,
    pub(crate) ledger: &'a L,
}

impl<'a> Payments<'a, Wallet> {
    pub fn of(wallet: &'a Wallet) -> Self {
        Self { store: &wallet.store, ledger: wallet }
    }
}

impl<L: Ledger> Payments<'_, L> {
    pub(crate) fn store(&self) -> MutexGuard<'_, Store> {
        lock(self.store)
    }

    /// **Important: the caller holds the writer lock, so payments are created strictly one by one
    pub async fn pay(
        &self,
        network: &mut impl Network,
        key: &str,
        payment: &Payment,
    ) -> Result<SendResult> {
        self.settle_interrupted()?;
        // The same request could have been finished while this one was waiting for the lock
        if let Some(result) = self.find_active(key, payment)? {
            return Ok(result);
        }
        self.ledger.check_ready()?;
        network.connect().await?;

        let previous = self.store().last_attempt(key)?;
        if let Some(previous) = &previous {
            require_not_mined(network, previous).await?;
        }
        let number = previous.map_or(1, |attempt| attempt.number + 1);
        let txid = self.create(key, payment, number)?;
        info!("Payment {key}: transaction {txid} created, attempt {number}");

        if let Err(cause) = self.deliver(network, &txid).await {
            warn!("Payment {key}: not delivered yet, will be repeated: {cause}");
        }
        let result = self.find(key)?;
        result.ok_or_else(|| WalletError::Internal("the payment is missing".into()))
    }

    /// **Important: the record is saved before the transaction exists. If anything fails in
    /// between, settle_interrupted finds out whether the transaction was created
    fn create(&self, key: &str, payment: &Payment, number: u32) -> Result<TxId> {
        let draft = self.ledger.prepare(payment)?;
        self.store().begin_attempt(key, payment, number)?;
        let created = self.ledger.create(draft);
        if let Err(cause) = &created {
            error!("Payment {key}: the creation has failed: {cause:?}");
        }
        self.settle_interrupted()?;

        let saved = self.store().last_attempt(key)?.filter(|saved| saved.number == number);
        match (saved.and_then(|attempt| attempt.txid), created) {
            (Some(txid), _) => Ok(txid),
            (None, Err(cause)) => Err(cause),
            (None, Ok(())) => Err(WalletError::Internal("the transaction is missing".into())),
        }
    }

    pub fn find(&self, key: &str) -> Result<Option<SendResult>> {
        let Some(attempt) = self.store().last_attempt(key)? else {
            return Ok(None);
        };
        let progress = self.ledger.progress()?;
        let mined_height = match &attempt.txid {
            Some(txid) => self.ledger.mined_height(txid)?,
            None => None,
        };
        let confirmations =
            mined_height.map_or(0, |height| (progress.scanned_height + 1).saturating_sub(height));
        Ok(Some(SendResult {
            state: state_of(&attempt, mined_height, &progress),
            txid: attempt.txid.map(|txid| txid.to_string()),
            confirmations,
            expiry_height: attempt.expiry_height,
            attempt: attempt.number,
            idempotency_key: attempt.key,
        }))
    }

    /// The same key with other data is an error, never a second payment.
    fn find_active(&self, key: &str, payment: &Payment) -> Result<Option<SendResult>> {
        let known = self.store().find_payment(key)?;
        if known.is_some_and(|known| known != *payment) {
            return Err(WalletError::IdempotencyConflict);
        }
        Ok(self.find(key)?.filter(|result| result.state != SendState::Expired))
    }
}

/// The last check before replacing an expired transaction: ask the network itself.
async fn require_not_mined(network: &mut impl Network, attempt: &Attempt) -> Result<()> {
    let Some(txid) = &attempt.txid else { return Ok(()) };
    if network.presence(txid).await? == Presence::Mined {
        error!("Payment {}: the transaction is mined, the wallet does not know it", attempt.key);
        return Err(WalletError::Syncing);
    }
    Ok(())
}

fn state_of(attempt: &Attempt, mined_height: Option<u32>, progress: &Progress) -> SendState {
    // Zero means that the transaction never expires
    let is_expired = attempt.expiry_height.is_some_and(|expiry| {
        expiry > 0 && progress.scanned_height > expiry + EXPIRY_MARGIN_BLOCKS
    });
    if mined_height.is_some() {
        SendState::Mined
    } else if attempt.txid.is_none() {
        SendState::Creating
    } else if progress.is_synced && is_expired {
        SendState::Expired
    } else if attempt.accepted {
        SendState::Broadcast
    } else {
        SendState::Creating
    }
}

#[cfg(test)]
#[path = "payment_tests.rs"]
mod tests;
