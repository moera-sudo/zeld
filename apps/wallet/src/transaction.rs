// SPDX-License-Identifier: AGPL-3.0-or-later
// The real ledger for payments: signs and stores transactions with the Zcash library.
use std::convert::Infallible;

use rand::{rand_core::UnwrapErr, rngs::SysRng};
use secrecy::{ExposeSecret, SecretString};
use uuid::Uuid;
use zcash_client_backend::{
    data_api::{
        Account, WalletRead,
        wallet::{SpendingKeys, create_proposed_transactions},
    },
    wallet::OvkPolicy,
};
use zcash_client_sqlite::{AccountUuid, util::SystemClock};
use zcash_keys::keys::UnifiedSpendingKey;
use zcash_protocol::{TxId, consensus::TEST_NETWORK};

use crate::{
    chain_db::{self, ChainDb, db_error},
    error::{Result, WalletError},
    keystore,
    payment::{Ledger, Progress, SignedTransaction},
    proposal::{self, TransferProposal},
    store::Payment,
    wallet::{Wallet, is_synced},
};

pub struct Draft {
    db: ChainDb,
    proposal: TransferProposal,
    spending_key: UnifiedSpendingKey,
}

impl Ledger for Wallet {
    type Draft = Draft;

    fn check_ready(&self) -> Result<()> {
        if !self.store().is_seed_confirmed()? {
            return Err(WalletError::SeedNotConfirmed);
        }
        self.unlocked_phrase()?;
        if !self.progress()?.is_synced {
            return Err(WalletError::Syncing);
        }
        Ok(())
    }

    fn progress(&self) -> Result<Progress> {
        let scanned_height = chain_db::scanned_height(&chain_db::open(&self.chain_path)?)?;
        Ok(Progress { scanned_height, is_synced: is_synced(self.network(), scanned_height) })
    }

    fn prepare(&self, payment: &Payment) -> Result<Draft> {
        let account = self.require_account()?;
        let phrase = self.unlocked_phrase()?;
        let mut db = chain_db::open(&self.chain_path)?;
        let proposal = proposal::propose(&self.config, &mut db, account, payment)?;
        if proposal.steps().len() != 1 {
            return Err(WalletError::Internal("a payment must fit into one transaction".into()));
        }
        let spending_key = derive_spending_key(&db, account, &phrase)?;
        Ok(Draft { db, proposal, spending_key })
    }

    /// Proofs take a few seconds of heavy work, other requests must not wait for them.
    fn create(&self, mut draft: Draft) -> Result<()> {
        let keys = SpendingKeys::from_unified_spending_key(draft.spending_key);
        let create = || {
            create_proposed_transactions::<_, _, Infallible, _, Infallible, _>(
                &mut draft.db,
                &TEST_NETWORK,
                &SystemClock,
                &mut UnwrapErr(SysRng),
                self.prover(),
                self.prover(),
                &keys,
                OvkPolicy::Sender,
                &draft.proposal,
                None,
            )
        };
        tokio::task::block_in_place(create)
            .map(|_| ())
            .map_err(|cause| db_error("transaction creation", &cause))
    }

    fn created_transactions(&self, amount_zat: u64) -> Result<Vec<TxId>> {
        chain_db::created_transactions(&self.chain_path, amount_zat)
    }

    fn signed_transaction(&self, txid: &TxId) -> Result<SignedTransaction> {
        chain_db::signed_transaction(&chain_db::open(&self.chain_path)?, txid)
    }

    fn mined_height(&self, txid: &TxId) -> Result<Option<u32>> {
        chain_db::mined_height(&chain_db::open(&self.chain_path)?, txid)
    }
}

fn derive_spending_key(
    db: &ChainDb,
    account: Uuid,
    phrase: &SecretString,
) -> Result<UnifiedSpendingKey> {
    let account = db
        .get_account(AccountUuid::from_uuid(account))
        .map_err(|cause| db_error("account", &cause))?
        .ok_or(WalletError::AccountNotFound)?;
    let derivation = account.source().key_derivation().ok_or(WalletError::AccountNotFound)?;
    let seed = keystore::derive_seed(phrase)?;
    UnifiedSpendingKey::from_seed(&TEST_NETWORK, seed.expose_secret(), derivation.account_index())
        .map_err(|cause| db_error("spending key", &cause))
}
