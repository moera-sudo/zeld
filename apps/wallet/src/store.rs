// SPDX-License-Identifier: AGPL-3.0-or-later
// Our own small database next to the wallet: which payments were requested and what was created.
// **Important: losing this file means losing the protection against double payments
use std::path::Path;

use rusqlite::{Connection, OptionalExtension, params};
use zcash_protocol::TxId;

use crate::error::Result;

const SCHEMA: &str = "
CREATE TABLE IF NOT EXISTS meta (name TEXT PRIMARY KEY, value TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS sends (
    idempotency_key TEXT PRIMARY KEY,
    to_address TEXT NOT NULL,
    amount_zat INTEGER NOT NULL,
    memo TEXT NOT NULL
);
-- A new attempt appears only when the transaction of the previous one has expired.
-- txid is empty from the moment before the transaction is created until it is saved here
CREATE TABLE IF NOT EXISTS attempts (
    idempotency_key TEXT NOT NULL REFERENCES sends (idempotency_key),
    number INTEGER NOT NULL,
    txid BLOB UNIQUE,
    expiry_height INTEGER,
    accepted INTEGER NOT NULL DEFAULT 0,
    PRIMARY KEY (idempotency_key, number)
);";

#[derive(Clone, Debug, PartialEq)]
pub struct Payment {
    pub to: String,
    pub amount_zat: u64,
    pub memo: String,
}

#[derive(Clone, Debug, PartialEq)]
pub struct Attempt {
    pub key: String,
    pub number: u32,
    pub txid: Option<TxId>,
    pub expiry_height: Option<u32>,
    /// A node has accepted the transaction at least once
    pub accepted: bool,
}

pub struct Store {
    db: Connection,
}

impl Store {
    pub fn open(path: &Path) -> Result<Self> {
        let db = Connection::open(path)?;
        // A record must be on the disk before the transaction is created
        db.pragma_update(None, "synchronous", "FULL")?;
        db.pragma_update(None, "foreign_keys", "ON")?;
        db.execute_batch(SCHEMA)?;
        Ok(Self { db })
    }

    pub fn is_seed_confirmed(&self) -> Result<bool> {
        let mut query = self.db.prepare("SELECT 1 FROM meta WHERE name = 'seed_confirmed'")?;
        Ok(query.exists([])?)
    }

    pub fn confirm_seed(&self) -> Result<()> {
        self.db.execute("INSERT OR REPLACE INTO meta VALUES ('seed_confirmed', '1')", [])?;
        Ok(())
    }

    pub fn find_payment(&self, key: &str) -> Result<Option<Payment>> {
        let query = "SELECT to_address, amount_zat, memo FROM sends WHERE idempotency_key = ?1";
        let payment = self.db.query_row(query, [key], |row| {
            Ok(Payment { to: row.get(0)?, amount_zat: row.get(1)?, memo: row.get(2)? })
        });
        Ok(payment.optional()?)
    }

    pub fn last_attempt(&self, key: &str) -> Result<Option<Attempt>> {
        let attempts = self.attempts("WHERE idempotency_key = ?1 ORDER BY number DESC", [key])?;
        Ok(attempts.into_iter().next())
    }

    /// Attempts interrupted between the record and the transaction, e.g. by a power failure.
    pub fn interrupted_attempts(&self) -> Result<Vec<Attempt>> {
        self.attempts("WHERE txid IS NULL", [])
    }

    /// Attempts whose transactions may still be waiting for a block.
    pub fn attempts_expiring_after(&self, height: u32) -> Result<Vec<Attempt>> {
        self.attempts("WHERE txid IS NOT NULL AND expiry_height > ?1", [height])
    }

    pub fn is_known_transaction(&self, txid: &TxId) -> Result<bool> {
        Ok(self.db.prepare("SELECT 1 FROM attempts WHERE txid = ?1")?.exists([txid.as_ref()])?)
    }

    /// Call it right before creating a transaction.
    pub fn begin_attempt(&mut self, key: &str, payment: &Payment, number: u32) -> Result<()> {
        let transaction = self.db.transaction()?;
        transaction.execute(
            "INSERT OR IGNORE INTO sends VALUES (?1, ?2, ?3, ?4)",
            params![key, payment.to, payment.amount_zat, payment.memo],
        )?;
        transaction.execute(
            "INSERT INTO attempts (idempotency_key, number) VALUES (?1, ?2)",
            params![key, number],
        )?;
        Ok(transaction.commit()?)
    }

    /// No transaction was created, so the key becomes free again.
    pub fn cancel_attempt(&mut self, key: &str, number: u32) -> Result<()> {
        let transaction = self.db.transaction()?;
        transaction.execute(
            "DELETE FROM attempts WHERE idempotency_key = ?1 AND number = ?2 AND txid IS NULL",
            params![key, number],
        )?;
        transaction.execute(
            "DELETE FROM sends WHERE idempotency_key = ?1
             AND NOT EXISTS (SELECT 1 FROM attempts WHERE idempotency_key = ?1)",
            [key],
        )?;
        Ok(transaction.commit()?)
    }

    pub fn save_transaction(
        &self,
        key: &str,
        number: u32,
        txid: &TxId,
        expiry_height: u32,
    ) -> Result<()> {
        self.db.execute(
            "UPDATE attempts SET txid = ?3, expiry_height = ?4
             WHERE idempotency_key = ?1 AND number = ?2",
            params![key, number, txid.as_ref(), expiry_height],
        )?;
        Ok(())
    }

    pub fn mark_accepted(&self, txid: &TxId) -> Result<()> {
        self.db.execute("UPDATE attempts SET accepted = 1 WHERE txid = ?1", [txid.as_ref()])?;
        Ok(())
    }

    fn attempts(&self, filter: &str, params: impl rusqlite::Params) -> Result<Vec<Attempt>> {
        let query = format!(
            "SELECT idempotency_key, number, txid, expiry_height, accepted FROM attempts {filter}"
        );
        let mut statement = self.db.prepare(&query)?;
        let rows = statement.query_map(params, |row| {
            Ok(Attempt {
                key: row.get(0)?,
                number: row.get(1)?,
                txid: row.get::<_, Option<[u8; 32]>>(2)?.map(TxId::from_bytes),
                expiry_height: row.get(3)?,
                accepted: row.get(4)?,
            })
        })?;
        Ok(rows.collect::<std::result::Result<_, _>>()?)
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    fn payment() -> Payment {
        Payment { to: "utest1x".into(), amount_zat: 5, memo: "memo".into() }
    }

    #[test]
    fn attempts_survive_restart() {
        let dir = crate::test_dir();
        let path = dir.join("zeld.sqlite");
        let mut store = Store::open(&path).unwrap();
        store.begin_attempt("salary:1", &payment(), 1).unwrap();
        drop(store);

        let store = Store::open(&path).unwrap();
        assert_eq!(store.find_payment("salary:1").unwrap(), Some(payment()));
        assert_eq!(store.interrupted_attempts().unwrap().len(), 1);
        store.save_transaction("salary:1", 1, &TxId::from_bytes([7; 32]), 100).unwrap();
        store.mark_accepted(&TxId::from_bytes([7; 32])).unwrap();
        assert!(store.is_known_transaction(&TxId::from_bytes([7; 32])).unwrap());
        assert!(store.interrupted_attempts().unwrap().is_empty());
        let attempt = store.last_attempt("salary:1").unwrap().unwrap();
        assert_eq!((attempt.number, attempt.expiry_height, attempt.accepted), (1, Some(100), true));
        assert_eq!(store.attempts_expiring_after(99).unwrap().len(), 1);
        assert!(store.attempts_expiring_after(100).unwrap().is_empty());
        std::fs::remove_dir_all(dir).unwrap();
    }

    #[test]
    fn cancelled_attempt_frees_the_key() {
        let mut store = Store::open(Path::new(":memory:")).unwrap();
        store.begin_attempt("key", &payment(), 1).unwrap();
        store.cancel_attempt("key", 1).unwrap();
        assert_eq!(store.find_payment("key").unwrap(), None);

        store.begin_attempt("key", &payment(), 1).unwrap();
        store.save_transaction("key", 1, &TxId::from_bytes([1; 32]), 10).unwrap();
        // An attempt with a transaction can never be removed
        store.cancel_attempt("key", 1).unwrap();
        assert_eq!(store.last_attempt("key").unwrap().unwrap().number, 1);
        // Cancelling the second attempt keeps the first one
        store.begin_attempt("key", &payment(), 2).unwrap();
        store.cancel_attempt("key", 2).unwrap();
        assert_eq!(store.last_attempt("key").unwrap().unwrap().number, 1);
        assert!(store.find_payment("key").unwrap().is_some());
    }

    #[test]
    fn one_attempt_number_is_used_once() {
        let mut store = Store::open(Path::new(":memory:")).unwrap();
        store.begin_attempt("key", &payment(), 1).unwrap();
        assert!(store.begin_attempt("key", &payment(), 1).is_err());
    }
}
