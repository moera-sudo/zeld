// SPDX-License-Identifier: AGPL-3.0-or-later
// The database of the Zcash library: accounts, scanned blocks, notes and transactions.
use std::{fmt::Debug, fs, io::ErrorKind, path::Path};

use rand::{rand_core::UnwrapErr, rngs::SysRng};
use rusqlite::{Connection, OptionalExtension, params};
use secrecy::SecretVec;
use uuid::Uuid;
use zcash_client_backend::data_api::{
    Account, AccountBirthday, WalletRead, WalletWrite, wallet::ConfirmationsPolicy,
};
use zcash_client_sqlite::{AccountUuid, WalletDb, util::SystemClock, wallet::init::init_wallet_db};
use zcash_keys::keys::UnifiedAddressRequest;
use zcash_protocol::{
    TxId,
    consensus::{BlockHeight, TEST_NETWORK, TestNetwork},
    memo::{Memo, MemoBytes},
};

use crate::{
    error::{Result, WalletError},
    payment::SignedTransaction,
};

pub type ChainDb = WalletDb<Connection, TestNetwork, SystemClock, UnwrapErr<SysRng>>;

pub struct Balance {
    pub spendable_zat: u64,
    pub pending_zat: u64,
}

pub struct Incoming {
    pub txid: TxId,
    pub amount_zat: u64,
    pub memo: Option<String>,
    pub height: Option<u32>,
}

/// Each caller opens its own connection, so reading never waits for synchronization.
pub fn open(path: &Path) -> Result<ChainDb> {
    WalletDb::for_path(path, TEST_NETWORK, SystemClock, UnwrapErr(SysRng))
        .map_err(|cause| db_error("open", &cause))
}

/// Apply library migrations, e.g. after an update of the service.
pub fn migrate(path: &Path) -> Result<()> {
    // The mode is stored in the file. With it readers do not block the writer
    Connection::open(path)?.pragma_update(None, "journal_mode", "WAL")?;
    init_wallet_db(&mut open(path)?, None).map_err(|cause| db_error("migration", &cause))
}

/// **Important: call it only while the seed phrase is not confirmed, the old account is lost
pub fn remove(path: &Path) -> Result<()> {
    for suffix in ["", "-wal", "-shm"] {
        let mut file = path.as_os_str().to_owned();
        file.push(suffix);
        match fs::remove_file(file) {
            Err(cause) if cause.kind() != ErrorKind::NotFound => {
                return Err(WalletError::internal("wallet database", cause));
            }
            _ => {}
        }
    }
    Ok(())
}

pub fn create_account(
    path: &Path,
    seed: &SecretVec<u8>,
    birthday: &AccountBirthday,
) -> Result<Uuid> {
    migrate(path)?;
    let (account, _) = open(path)?
        .create_account("company", seed, birthday, None)
        .map_err(|cause| db_error("account creation", &cause))?;
    Ok(account.expose_uuid())
}

pub fn find_account(path: &Path) -> Result<Option<Uuid>> {
    if !path.exists() {
        return Ok(None);
    }
    let accounts = open(path)?.get_account_ids().map_err(|cause| db_error("accounts", &cause))?;
    Ok(accounts.first().map(AccountUuid::expose_uuid))
}

/// An address with a single Orchard receiver. Payments to it settle in the Ironwood pool.
pub fn address(db: &ChainDb, account: Uuid) -> Result<String> {
    let account = db
        .get_account(AccountUuid::from_uuid(account))
        .map_err(|cause| db_error("account", &cause))?
        .ok_or(WalletError::AccountNotFound)?;
    let key = account.ufvk().ok_or(WalletError::AccountNotFound)?;
    let (address, _) = key
        .default_address(UnifiedAddressRequest::ORCHARD)
        .map_err(|cause| db_error("address", &cause))?;
    Ok(address.encode(&TEST_NETWORK))
}

/// All blocks up to this height are scanned, there are no gaps below it.
pub fn scanned_height(db: &ChainDb) -> Result<u32> {
    let block = db.block_fully_scanned().map_err(|cause| db_error("scanned height", &cause))?;
    Ok(block.map_or(0, |block| block.block_height().into()))
}

pub fn balance(db: &ChainDb, account: Uuid, policy: ConfirmationsPolicy) -> Result<Balance> {
    let summary = db.get_wallet_summary(policy).map_err(|cause| db_error("balance", &cause))?;
    let balance = summary
        .as_ref()
        .and_then(|summary| summary.account_balances().get(&AccountUuid::from_uuid(account)));
    // There is no summary until the first blocks are scanned
    Ok(balance.map_or(Balance { spendable_zat: 0, pending_zat: 0 }, |balance| Balance {
        spendable_zat: balance.spendable_value().into_u64(),
        pending_zat: balance.change_pending_confirmation().into_u64()
            + balance.value_pending_spendability().into_u64(),
    }))
}

pub fn mined_height(db: &ChainDb, txid: &TxId) -> Result<Option<u32>> {
    let height = db.get_tx_height(*txid).map_err(|cause| db_error("transaction height", &cause))?;
    Ok(height.map(BlockHeight::into))
}

/// The complete transaction as it goes to the network.
pub fn signed_transaction(db: &ChainDb, txid: &TxId) -> Result<SignedTransaction> {
    let transaction =
        db.get_transaction(*txid)
            .map_err(|cause| db_error("transaction", &cause))?
            .ok_or_else(|| WalletError::Internal("a created transaction is missing".into()))?;
    let mut data = Vec::new();
    transaction.write(&mut data).map_err(|cause| db_error("transaction", &cause))?;
    Ok(SignedTransaction { data, expiry_height: transaction.expiry_height().into() })
}

/// **Important: these tables are internal for the library, so a test checks this query
pub fn created_transactions(path: &Path, amount_zat: u64) -> Result<Vec<TxId>> {
    let db = Connection::open(path)?;
    let mut query = db.prepare(
        "SELECT DISTINCT t.id_tx, t.txid FROM transactions t
         JOIN sent_notes s ON s.transaction_id = t.id_tx
         WHERE t.created IS NOT NULL AND s.value = ?1 ORDER BY t.id_tx DESC",
    )?;
    let rows = query.query_map([amount_zat], |row| row.get(1).map(TxId::from_bytes))?;
    Ok(rows.collect::<std::result::Result<_, _>>()?)
}

pub fn incoming(path: &Path, account: Uuid, since_height: u32) -> Result<Vec<Incoming>> {
    let db = Connection::open(path)?;
    let mut query = db.prepare(
        "SELECT txid, value, memo, tx_mined_height FROM v_tx_outputs
         WHERE to_account_uuid = ?1 AND from_account_uuid IS NULL AND is_change = 0
           AND (tx_mined_height IS NULL OR tx_mined_height >= ?2)
         ORDER BY tx_mined_height IS NULL, tx_mined_height",
    )?;
    let rows = query.query_map(params![account, since_height], |row| {
        Ok(Incoming {
            txid: TxId::from_bytes(row.get(0)?),
            amount_zat: row.get(1)?,
            memo: memo_text(row.get(2)?),
            height: row.get(3)?,
        })
    })?;
    Ok(rows.collect::<std::result::Result<_, _>>()?)
}

pub fn sent_memo(path: &Path, txid: &TxId) -> Result<Option<String>> {
    let db = Connection::open(path)?;
    // Change has no address. A payment to the own address is marked as change, but has one
    let mut query = db.prepare(
        "SELECT memo FROM v_tx_outputs
         WHERE txid = ?1 AND from_account_uuid IS NOT NULL AND to_address IS NOT NULL",
    )?;
    let memo: Option<Option<Vec<u8>>> =
        query.query_row([txid.as_ref()], |row| row.get(0)).optional()?;
    Ok(memo.and_then(memo_text))
}

fn memo_text(memo: Option<Vec<u8>>) -> Option<String> {
    match Memo::try_from(MemoBytes::from_bytes(&memo?).ok()?).ok()? {
        Memo::Text(text) => Some(text.to_string()),
        _ => None,
    }
}

pub fn db_error(context: &str, cause: &impl Debug) -> WalletError {
    WalletError::Internal(format!("{context}: {}", error_name(cause)))
}

/// Errors of the library may contain amounts and addresses, so only their type is logged.
pub fn error_name(cause: &impl Debug) -> String {
    let is_name = |c: &char| c.is_ascii_alphabetic() || "(_:".contains(*c);
    format!("{cause:?}").chars().take_while(is_name).take(120).collect()
}

#[cfg(test)]
mod tests {
    use std::path::PathBuf;

    use zcash_client_backend::data_api::chain::ChainState;
    use zcash_primitives::block::BlockHash;

    use super::*;
    use crate::{address, keystore};

    /// A wallet with one account in a new folder.
    fn create_wallet() -> (PathBuf, Uuid) {
        let path = crate::test_dir().join("wallet.sqlite");
        assert_eq!(find_account(&path).unwrap(), None);
        let seed = keystore::derive_seed(&keystore::generate_phrase()).unwrap();
        let state = ChainState::empty(BlockHeight::from_u32(4_000_000), BlockHash([0; 32]));
        let birthday = AccountBirthday::from_parts(state, None);
        let account = create_account(&path, &seed, &birthday).unwrap();
        (path, account)
    }

    fn remove_wallet(path: &Path) {
        remove(path).unwrap();
        assert_eq!(find_account(path).unwrap(), None);
        fs::remove_dir_all(path.parent().unwrap()).unwrap();
    }

    #[test]
    fn own_address_is_recognized() {
        let (path, account) = create_wallet();
        assert_eq!(find_account(&path).unwrap(), Some(account));
        let db = open(&path).unwrap();
        assert_eq!(scanned_height(&db).unwrap(), 0);

        let own = super::address(&db, account).unwrap();
        assert!(own.starts_with("utest1"));
        address::require_recipient(&own).unwrap();
        let wrong_letter = if &own[20..21] == "q" { "p" } else { "q" };
        let damaged = format!("{}{wrong_letter}{}", &own[..20], &own[21..]);
        assert!(!address::inspect(&damaged).valid);
        remove_wallet(&path);
    }

    /// Fails when an update of the library changes the tables that we read directly.
    #[test]
    fn queries_match_the_library_tables() {
        let (path, account) = create_wallet();
        // Two own payments, one of them with change, and a foreign one. Only what this service created has a creation time
        Connection::open(&path)
            .unwrap()
            .execute_batch(
                "INSERT INTO transactions (id_tx, txid, created, min_observed_height) VALUES
                     (1, x'0101010101010101010101010101010101010101010101010101010101010101', '2026-01-01', 1),
                     (2, x'0202020202020202020202020202020202020202020202020202020202020202', '2026-01-01', 1),
                     (3, x'0303030303030303030303030303030303030303030303030303030303030303', NULL, 1);
                 INSERT INTO sent_notes
                     (transaction_id, output_pool, output_index, from_account_id, to_address, value, memo)
                 SELECT 1, 3, 0, id, 'utest1a', 5, CAST('first' AS BLOB) FROM accounts UNION ALL
                 SELECT 1, 3, 1, id, NULL, 90, x'f6' FROM accounts UNION ALL
                 SELECT 2, 3, 0, id, 'utest1b', 5, NULL FROM accounts UNION ALL
                 SELECT 3, 3, 0, id, 'utest1c', 5, NULL FROM accounts;",
            )
            .unwrap();
        let txid = |byte| TxId::from_bytes([byte; 32]);
        assert_eq!(created_transactions(&path, 5).unwrap(), [txid(2), txid(1)]);
        assert!(created_transactions(&path, 6).unwrap().is_empty());
        assert_eq!(sent_memo(&path, &txid(1)).unwrap().as_deref(), Some("first"));
        assert_eq!(sent_memo(&path, &txid(2)).unwrap(), None);
        assert_eq!(sent_memo(&path, &txid(9)).unwrap(), None);
        assert!(incoming(&path, account, 0).unwrap().is_empty());
        remove_wallet(&path);
    }

    #[test]
    fn error_name_has_no_data() {
        let cause = Some(Err::<(), _>(("address", 5)));
        assert_eq!(error_name(&cause), "Some(Err((");
    }

    #[test]
    fn only_text_memos_are_shown() {
        let memo = |bytes: &[u8]| memo_text(Some(bytes.to_vec()));
        assert_eq!(memo("зарплата".as_bytes()).as_deref(), Some("зарплата"));
        assert_eq!(memo(&[0xf6]), None);
        assert_eq!(memo(&[0xff, 1]), None);
        assert_eq!(memo_text(None), None);
    }
}
