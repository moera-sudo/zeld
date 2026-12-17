// SPDX-License-Identifier: AGPL-3.0-or-later
// What happens to payments after a crash or a network failure. The caller holds the writer lock.
use tracing::warn;
use zcash_protocol::TxId;

use crate::{
    error::Result,
    payment::{Ledger, Network, Payments, Presence},
};

impl<L: Ledger> Payments<'_, L> {
    /// Find out what happened to payments interrupted during the creation of a transaction.
    pub fn settle_interrupted(&self) -> Result<()> {
        let interrupted = self.store().interrupted_attempts()?;
        for attempt in interrupted {
            if let Some(txid) = self.find_unrecorded(&attempt.key)? {
                let expiry_height = self.ledger.signed_transaction(&txid)?.expiry_height;
                self.store().save_transaction(
                    &attempt.key,
                    attempt.number,
                    &txid,
                    expiry_height,
                )?;
            } else {
                warn!("Payment {}: no transaction was created, the key is free", attempt.key);
                self.store().cancel_attempt(&attempt.key, attempt.number)?;
            }
        }
        Ok(())
    }

    /// Payments are created one by one, so a transaction without a record belongs to the
    /// interrupted payment.
    fn find_unrecorded(&self, key: &str) -> Result<Option<TxId>> {
        let Some(payment) = self.store().find_payment(key)? else {
            return Ok(None);
        };
        for txid in self.ledger.created_transactions(payment.amount_zat)? {
            if !self.store().is_known_transaction(&txid)? {
                return Ok(Some(txid));
            }
        }
        Ok(None)
    }

    /// Send again everything that is not in a block yet.
    pub async fn rebroadcast(&self, network: &mut impl Network) -> Result<()> {
        let scanned_height = self.ledger.progress()?.scanned_height;
        let attempts = self.store().attempts_expiring_after(scanned_height)?;
        for txid in attempts.into_iter().filter_map(|attempt| attempt.txid) {
            if self.ledger.mined_height(&txid)?.is_none() {
                self.deliver(network, &txid).await?;
            }
        }
        Ok(())
    }

    /// It is always the same transaction, so repeating it can never pay twice.
    pub async fn deliver(&self, network: &mut impl Network, txid: &TxId) -> Result<()> {
        // The node refuses a transaction it already has, so first ask whether it is known
        let is_known = network.presence(txid).await? != Presence::Unknown;
        let data = self.ledger.signed_transaction(txid)?.data;
        if is_known || network.broadcast(data).await? {
            self.store().mark_accepted(txid)?;
        }
        Ok(())
    }
}
