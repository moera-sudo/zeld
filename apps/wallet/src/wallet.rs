// SPDX-License-Identifier: AGPL-3.0-or-later
// State of the service: which wallet exists, whether it is unlocked and how far it is scanned.
use std::{
    fs::{self, Permissions},
    os::unix::fs::PermissionsExt,
    path::PathBuf,
    sync::{Mutex, MutexGuard, OnceLock},
};

use secrecy::SecretString;
use serde::Serialize;
use tracing::{info, warn};
use uuid::Uuid;
use zcash_proofs::prover::LocalTxProver;
use zcash_protocol::TxId;

use crate::{
    chain_db::{self, Balance, Incoming},
    config::Config,
    error::{Result, WalletError},
    keystore,
    store::Store,
};

/// The wallet may be a few blocks behind and still be ready to send.
const SYNCED_LAG_BLOCKS: u32 = 3;

pub struct Wallet {
    pub config: Config,
    pub chain_path: PathBuf,
    pub seed_path: PathBuf,
    pub(crate) store: Mutex<Store>,
    /// Present only while the wallet is unlocked
    phrase: Mutex<Option<SecretString>>,
    network: Mutex<NetworkState>,
    prover: OnceLock<LocalTxProver>,
    /// Held while the wallet database is changed: synchronization, sending and creation.
    /// **Important: without it two payments could spend the same money
    pub writer: tokio::sync::Mutex<()>,
}

#[derive(Clone, Copy, Default)]
pub struct NetworkState {
    pub connected: bool,
    pub chain_height: u32,
}

#[derive(Serialize)]
pub struct Status {
    network: &'static str,
    connected: bool,
    initialized: bool,
    account_id: Option<Uuid>,
    seed_confirmed: bool,
    locked: bool,
    synced: bool,
    chain_height: u32,
    scanned_height: u32,
}

impl Wallet {
    pub fn open(config: Config) -> Result<Self> {
        // The wallet database shows the whole payment history, so only the service may read it
        fs::create_dir_all(&config.data_dir)
            .and_then(|()| fs::set_permissions(&config.data_dir, Permissions::from_mode(0o700)))
            .map_err(|cause| WalletError::internal("data folder", cause))?;
        let chain_path = config.data_dir.join("wallet.sqlite");
        if chain_path.exists() {
            chain_db::migrate(&chain_path)?;
        }
        Ok(Self {
            store: Mutex::new(Store::open(&config.data_dir.join("zeld.sqlite"))?),
            seed_path: config.data_dir.join("seed.age"),
            chain_path,
            phrase: Mutex::new(None),
            network: Mutex::new(NetworkState::default()),
            prover: OnceLock::new(),
            writer: tokio::sync::Mutex::new(()),
            config,
        })
    }

    pub fn store(&self) -> MutexGuard<'_, Store> {
        lock(&self.store)
    }

    pub fn prover(&self) -> &LocalTxProver {
        self.prover.get_or_init(LocalTxProver::bundled)
    }

    pub fn network(&self) -> NetworkState {
        *lock(&self.network)
    }

    pub fn set_network(&self, state: NetworkState) {
        let previous = std::mem::replace(&mut *lock(&self.network), state);
        if previous.connected != state.connected {
            info!("Connected to the Zcash network: {}", state.connected);
        }
    }

    // Access to the keys

    pub fn unlock(&self, password: &SecretString) -> Result<()> {
        self.require_account()?;
        let phrase = tokio::task::block_in_place(|| keystore::load(&self.seed_path, password))
            .inspect_err(|cause| warn!("The wallet has not been unlocked: {cause}"))?;
        self.remember_phrase(phrase);
        info!("The wallet has been unlocked");
        Ok(())
    }

    pub fn lock(&self) {
        self.forget_phrase();
        info!("The wallet has been locked");
    }

    pub fn remember_phrase(&self, phrase: SecretString) {
        *lock(&self.phrase) = Some(phrase);
    }

    /// The memory is cleared by the SecretString itself.
    pub fn forget_phrase(&self) {
        *lock(&self.phrase) = None;
    }

    pub fn unlocked_phrase(&self) -> Result<SecretString> {
        lock(&self.phrase).clone().ok_or(WalletError::Locked)
    }

    // Reading, works without the password

    pub fn status(&self) -> Result<Status> {
        let network = self.network();
        let account_id = chain_db::find_account(&self.chain_path)?;
        let scanned_height = match account_id {
            Some(_) => chain_db::scanned_height(&chain_db::open(&self.chain_path)?)?,
            None => 0,
        };
        Ok(Status {
            network: "testnet",
            connected: network.connected,
            initialized: account_id.is_some(),
            account_id,
            seed_confirmed: account_id.is_some() && self.store().is_seed_confirmed()?,
            locked: lock(&self.phrase).is_none(),
            synced: is_synced(network, scanned_height),
            chain_height: network.chain_height,
            scanned_height,
        })
    }

    pub fn address(&self, account: &str) -> Result<String> {
        let account = self.find_account(account)?;
        if !self.store().is_seed_confirmed()? {
            return Err(WalletError::SeedNotConfirmed);
        }
        chain_db::address(&chain_db::open(&self.chain_path)?, account)
    }

    pub fn balance(&self, account: &str) -> Result<Balance> {
        let account = self.find_account(account)?;
        let db = chain_db::open(&self.chain_path)?;
        chain_db::balance(&db, account, self.config.confirmations)
    }

    pub fn incoming(&self, account: &str, since_height: u32) -> Result<Vec<Incoming>> {
        let account = self.find_account(account)?;
        chain_db::incoming(&self.chain_path, account, since_height)
    }

    pub fn sent_memo(&self, txid: &str) -> Result<Option<String>> {
        self.require_account()?;
        match parse_txid(txid) {
            Some(txid) => chain_db::sent_memo(&self.chain_path, &txid),
            None => Ok(None),
        }
    }

    pub fn require_account(&self) -> Result<Uuid> {
        chain_db::find_account(&self.chain_path)?.ok_or(WalletError::NotInitialized)
    }

    pub fn find_account(&self, account: &str) -> Result<Uuid> {
        let existing = self.require_account()?;
        match Uuid::parse_str(account) {
            Ok(account) if account == existing => Ok(account),
            _ => Err(WalletError::AccountNotFound),
        }
    }
}

pub fn is_synced(network: NetworkState, scanned_height: u32) -> bool {
    network.connected
        && scanned_height > 0
        && scanned_height + SYNCED_LAG_BLOCKS >= network.chain_height
}

/// Transaction ids are shown in the reverse byte order.
fn parse_txid(txid: &str) -> Option<TxId> {
    if txid.len() != 64 || !txid.bytes().all(|byte| byte.is_ascii_hexdigit()) {
        return None;
    }
    let mut bytes = [0; 32];
    for (index, byte) in bytes.iter_mut().rev().enumerate() {
        *byte = u8::from_str_radix(&txid[index * 2..index * 2 + 2], 16).ok()?;
    }
    Some(TxId::from_bytes(bytes))
}

/// A panic in another request must not stop the whole service.
pub fn lock<T>(mutex: &Mutex<T>) -> MutexGuard<'_, T> {
    mutex.lock().unwrap_or_else(|poisoned| poisoned.into_inner())
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn synced_means_connected_and_close_to_the_tip() {
        let online = NetworkState { connected: true, chain_height: 100 };
        assert!(is_synced(online, 97));
        assert!(!is_synced(online, 96));
        assert!(!is_synced(NetworkState { connected: false, ..online }, 100));
        assert!(!is_synced(NetworkState { connected: true, chain_height: 0 }, 0));
    }

    #[test]
    fn txid_is_parsed_in_display_order() {
        let mut bytes = [0; 32];
        bytes[0] = 0xab;
        bytes[31] = 0x01;
        let txid = TxId::from_bytes(bytes);
        assert_eq!(parse_txid(&txid.to_string()), Some(txid));
        assert_eq!(parse_txid("zz"), None);
        assert_eq!(parse_txid(&"я".repeat(32)), None);
    }
}
