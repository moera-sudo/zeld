// SPDX-License-Identifier: AGPL-3.0-or-later
// Background synchronization: new blocks, details of found transactions and repeated delivery.
use std::{collections::BTreeSet, sync::Arc, thread};

use tracing::{debug, info, warn};
use zcash_client_backend::{
    data_api::{
        TransactionDataRequest, TransactionStatus, WalletRead, WalletWrite,
        wallet::decrypt_and_store_transaction,
    },
    proto::service::RawTransaction,
};
use zcash_primitives::transaction::Transaction;
use zcash_protocol::{
    TxId,
    consensus::{BlockHeight, BranchId, TEST_NETWORK},
};

use crate::{
    block_cache::MemoryBlocks,
    chain_db::{self, ChainDb, db_error},
    error::{Result, WalletError},
    network::{self, Client, Connection},
    payment::Payments,
    wallet::{NetworkState, Wallet},
};

const BATCH_SIZE: u32 = 1_000;
/// After a reorganization go back a little further than the last common block we know.
const REORG_MARGIN: u32 = 10;

/// Scanning is heavy, so it has its own thread and does not slow down the HTTP API.
pub fn start(wallet: Arc<Wallet>) -> Result<()> {
    let runtime = tokio::runtime::Builder::new_current_thread()
        .enable_all()
        .build()
        .map_err(|cause| WalletError::internal("sync runtime", cause))?;
    let run = move || runtime.block_on(run_forever(&wallet));
    thread::Builder::new()
        .name("sync".into())
        .spawn(run)
        .map_err(|cause| WalletError::internal("sync thread", cause))?;
    Ok(())
}

async fn run_forever(wallet: &Wallet) {
    let mut connection = Connection::new(&wallet.config.lightwalletd_url);
    let mut interval = tokio::time::interval(wallet.config.sync_interval);
    interval.set_missed_tick_behavior(tokio::time::MissedTickBehavior::Delay);
    loop {
        interval.tick().await;
        if let Err(cause) = run_once(wallet, &mut connection).await {
            warn!("Synchronization failed, will be repeated: {cause}");
            if let WalletError::Internal(details) = &cause {
                warn!("{details}");
            }
            // The next round starts with a new connection
            connection.reset();
            if matches!(cause, WalletError::NetworkUnavailable) {
                wallet.set_network(NetworkState { connected: false, ..wallet.network() });
            }
        }
    }
}

async fn run_once(wallet: &Wallet, connection: &mut Connection) -> Result<()> {
    let client = connection.client().await?;
    let chain_height = network::latest_height(client).await?;
    wallet.set_network(NetworkState { connected: true, chain_height });
    if !wallet.store().is_seed_confirmed()? {
        return Ok(());
    }

    let _writer = wallet.writer.lock().await;
    Payments::of(wallet).settle_interrupted()?;
    let mut db = chain_db::open(&wallet.chain_path)?;
    if !rewind_if_diverged(&mut db, client).await? {
        debug!("The server is behind the wallet, waiting");
        return Ok(());
    }
    let before = chain_db::scanned_height(&db)?;
    zcash_client_backend::sync::run(
        client,
        &TEST_NETWORK,
        &MemoryBlocks::default(),
        &mut db,
        BATCH_SIZE,
    )
    .await
    .map_err(|cause| db_error("scanning", &cause))?;
    load_transaction_details(&mut db, client, chain_height).await?;

    let scanned = chain_db::scanned_height(&db)?;
    if scanned > before {
        info!("Synchronized to block {scanned}");
    }
    Payments::of(wallet).rebroadcast(connection).await
}

/// The library finds a reorganization only when a new block arrives above the scanned ones.
/// A shorter chain has to be noticed here. False means that the server is just late.
async fn rewind_if_diverged(db: &mut ChainDb, client: &mut Client) -> Result<bool> {
    let scanned = db.block_max_scanned().map_err(|cause| db_error("scanned block", &cause))?;
    let Some(scanned) = scanned.map(|block| block.block_height()) else {
        return Ok(true);
    };
    let (height, hash) = network::latest_block(client).await?;
    let height = BlockHeight::from_u32(height);
    if height >= scanned {
        return Ok(true);
    }
    let known = db.get_block_hash(height).map_err(|cause| db_error("block hash", &cause))?;
    if known.is_some_and(|known| known.0[..] == hash[..]) {
        return Ok(false);
    }
    let target = height.saturating_sub(REORG_MARGIN);
    warn!("The chain has been reorganized, rewinding to block {target}");
    db.truncate_to_height(target).map_err(|cause| db_error("rewind", &cause))?;
    Ok(true)
}

/// Compact blocks have no memos, so complete transactions are loaded separately.
async fn load_transaction_details(
    db: &mut ChainDb,
    client: &mut Client,
    chain_height: u32,
) -> Result<()> {
    let mut finished = BTreeSet::new();
    loop {
        let requests = db
            .transaction_data_requests()
            .map_err(|cause| db_error("transaction requests", &cause))?;
        let new: Vec<_> = requests.into_iter().filter(|new| !finished.contains(new)).collect();
        if new.is_empty() {
            return Ok(());
        }
        for request in new {
            match &request {
                TransactionDataRequest::GetStatus(txid) => {
                    let found = network::find_transaction(client, *txid).await?;
                    save_status(db, *txid, found.as_ref())?;
                }
                TransactionDataRequest::Enhancement(txid) => {
                    match network::find_transaction(client, *txid).await? {
                        Some(found) => save_details(db, &found, chain_height)?,
                        None => save_status(db, *txid, None)?,
                    }
                }
            }
            finished.insert(request);
        }
    }
}

fn save_status(db: &mut ChainDb, txid: TxId, found: Option<&RawTransaction>) -> Result<()> {
    let status = match found {
        None => TransactionStatus::TxidNotRecognized,
        Some(found) => network::mined_height(found)
            .map_or(TransactionStatus::NotInMainChain, |height| {
                TransactionStatus::Mined(BlockHeight::from_u32(height))
            }),
    };
    db.set_transaction_status(txid, status).map_err(|cause| db_error("transaction status", &cause))
}

fn save_details(db: &mut ChainDb, found: &RawTransaction, chain_height: u32) -> Result<()> {
    let mined_height = network::mined_height(found).map(BlockHeight::from_u32);
    let height = mined_height.unwrap_or(BlockHeight::from_u32(chain_height));
    let transaction =
        Transaction::read(&found.data[..], BranchId::for_height(&TEST_NETWORK, height))
            .map_err(|cause| db_error("transaction format", &cause))?;
    decrypt_and_store_transaction(&TEST_NETWORK, db, &transaction, mined_height)
        .map_err(|cause| db_error("transaction details", &cause))
}
