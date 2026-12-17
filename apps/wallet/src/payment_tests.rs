// SPDX-License-Identifier: AGPL-3.0-or-later
// The whole way of a payment with a simulated wallet and network, including crashes.
use std::{
    cell::{Cell, RefCell},
    path::Path,
};

use super::*;

const KEY: &str = "salary:e1:p1";
const EXPIRY_BLOCKS: u32 = 120;

#[derive(Default)]
struct FakeLedger {
    height: Cell<u32>,
    is_behind: Cell<bool>,
    is_locked: Cell<bool>,
    has_no_money: Cell<bool>,
    creation: Cell<Creation>,
    /// Amount and expiry height, the id is the position
    created: RefCell<Vec<(u64, u32)>>,
    mined: RefCell<Vec<(TxId, u32)>>,
}

#[derive(Clone, Copy, Default, PartialEq)]
enum Creation {
    #[default]
    Works,
    FailsBefore,
    /// The transaction is saved, but the service does not learn about it
    FailsAfter,
}

impl FakeLedger {
    fn mine(&self, txid: TxId) {
        self.height.set(self.height.get() + 1);
        self.mined.borrow_mut().push((txid, self.height.get()));
    }
}

impl Ledger for FakeLedger {
    type Draft = u64;

    fn check_ready(&self) -> Result<()> {
        if self.is_locked.get() { Err(WalletError::Locked) } else { Ok(()) }
    }

    fn progress(&self) -> Result<Progress> {
        Ok(Progress { scanned_height: self.height.get(), is_synced: !self.is_behind.get() })
    }

    fn prepare(&self, payment: &Payment) -> Result<u64> {
        if self.has_no_money.get() {
            return Err(WalletError::InsufficientFunds);
        }
        Ok(payment.amount_zat)
    }

    fn create(&self, amount_zat: u64) -> Result<()> {
        let failure = || Err(WalletError::Internal("simulated".into()));
        if self.creation.get() == Creation::FailsBefore {
            return failure();
        }
        self.created.borrow_mut().push((amount_zat, self.height.get() + EXPIRY_BLOCKS));
        if self.creation.get() == Creation::FailsAfter { failure() } else { Ok(()) }
    }

    fn created_transactions(&self, amount_zat: u64) -> Result<Vec<TxId>> {
        let created = self.created.borrow();
        let matching = (0..created.len()).rev().filter(|index| created[*index].0 == amount_zat);
        Ok(matching.map(txid).collect())
    }

    fn signed_transaction(&self, txid: &TxId) -> Result<SignedTransaction> {
        let index = txid.as_ref()[0];
        let (_, expiry_height) = self.created.borrow()[usize::from(index)];
        Ok(SignedTransaction { data: vec![index], expiry_height })
    }

    fn mined_height(&self, txid: &TxId) -> Result<Option<u32>> {
        let mined = self.mined.borrow();
        Ok(mined.iter().find(|(id, _)| id == txid).map(|(_, height)| *height))
    }
}

#[derive(Default)]
struct FakeNetwork {
    is_down: bool,
    refuses: bool,
    /// The connection breaks after the transaction is created
    breaks_on_delivery: bool,
    waiting: Vec<TxId>,
    mined: Vec<TxId>,
    broadcasts: usize,
}

impl Network for FakeNetwork {
    async fn connect(&mut self) -> Result<()> {
        if self.is_down { Err(WalletError::NetworkUnavailable) } else { Ok(()) }
    }

    async fn presence(&mut self, txid: &TxId) -> Result<Presence> {
        self.connect().await?;
        Ok(match txid {
            txid if self.mined.contains(txid) => Presence::Mined,
            txid if self.waiting.contains(txid) => Presence::Waiting,
            _ => Presence::Unknown,
        })
    }

    async fn broadcast(&mut self, data: Vec<u8>) -> Result<bool> {
        if self.is_down || self.breaks_on_delivery {
            return Err(WalletError::NetworkUnavailable);
        }
        self.broadcasts += 1;
        if !self.refuses {
            self.waiting.push(txid(usize::from(data[0])));
        }
        Ok(!self.refuses)
    }
}

struct Fixture {
    store: Mutex<Store>,
    ledger: FakeLedger,
    network: FakeNetwork,
}

impl Fixture {
    fn new() -> Self {
        let ledger = FakeLedger::default();
        ledger.height.set(1_000);
        let store = Mutex::new(Store::open(Path::new(":memory:")).unwrap());
        Self { store, ledger, network: FakeNetwork::default() }
    }

    async fn pay(&mut self, key: &str, payment: &Payment) -> Result<SendResult> {
        let payments = Payments { store: &self.store, ledger: &self.ledger };
        payments.pay(&mut self.network, key, payment).await
    }

    fn payments(&self) -> Payments<'_, FakeLedger> {
        Payments { store: &self.store, ledger: &self.ledger }
    }

    fn state(&self) -> Option<SendState> {
        self.payments().find(KEY).unwrap().map(|result| result.state)
    }

    fn created(&self) -> usize {
        self.ledger.created.borrow().len()
    }

    fn skip_blocks(&self, blocks: u32) {
        self.ledger.height.set(self.ledger.height.get() + blocks);
    }
}

fn txid(index: usize) -> TxId {
    let mut bytes = [0; 32];
    bytes[0] = u8::try_from(index).unwrap();
    TxId::from_bytes(bytes)
}

fn payment(amount_zat: u64) -> Payment {
    Payment { to: "utest1x".into(), amount_zat, memo: "memo".into() }
}

#[tokio::test]
async fn payment_is_created_delivered_and_mined() {
    let mut test = Fixture::new();
    let sent = test.pay(KEY, &payment(5)).await.unwrap();
    assert_eq!((sent.state, sent.attempt, sent.confirmations), (SendState::Broadcast, 1, 0));
    assert_eq!(sent.txid, Some(txid(0).to_string()));
    assert_eq!(sent.expiry_height, Some(1_120));

    test.ledger.mine(txid(0));
    test.skip_blocks(2);
    let mined = test.payments().find(KEY).unwrap().unwrap();
    assert_eq!((mined.state, mined.confirmations), (SendState::Mined, 3));
    // Mined is final even when the expiry height has passed
    test.skip_blocks(500);
    assert_eq!(test.pay(KEY, &payment(5)).await.unwrap().state, SendState::Mined);
    assert_eq!(test.created(), 1);
}

#[tokio::test]
async fn repeat_returns_the_same_transaction() {
    let mut test = Fixture::new();
    let first = test.pay(KEY, &payment(5)).await.unwrap();
    // Even when a new payment would be impossible
    test.ledger.is_locked.set(true);
    test.network.is_down = true;
    assert_eq!(test.pay(KEY, &payment(5)).await.unwrap().txid, first.txid);
    assert_eq!((test.created(), test.network.broadcasts), (1, 1));
}

#[tokio::test]
async fn same_key_with_other_data_is_refused() {
    let mut test = Fixture::new();
    test.pay(KEY, &payment(5)).await.unwrap();
    let other_memo = Payment { memo: "other".into(), ..payment(5) };
    let other_address = Payment { to: "utest1y".into(), ..payment(5) };
    for changed in [payment(6), other_memo, other_address] {
        let refused = test.pay(KEY, &changed).await;
        assert!(matches!(refused, Err(WalletError::IdempotencyConflict)));
    }
    assert_eq!(test.created(), 1);
}

#[tokio::test]
async fn refusal_leaves_the_key_free() {
    let mut test = Fixture::new();
    test.ledger.has_no_money.set(true);
    assert!(matches!(test.pay(KEY, &payment(5)).await, Err(WalletError::InsufficientFunds)));
    test.ledger.is_locked.set(true);
    assert!(matches!(test.pay(KEY, &payment(5)).await, Err(WalletError::Locked)));
    test.ledger.is_locked.set(false);
    test.network.is_down = true;
    assert!(matches!(test.pay(KEY, &payment(5)).await, Err(WalletError::NetworkUnavailable)));
    assert_eq!((test.state(), test.created()), (None, 0));

    test.ledger.has_no_money.set(false);
    test.network.is_down = false;
    // Other data is allowed, because nothing was recorded
    assert_eq!(test.pay(KEY, &payment(6)).await.unwrap().attempt, 1);
}

#[tokio::test]
async fn failed_creation_can_be_repeated() {
    let mut test = Fixture::new();
    test.ledger.creation.set(Creation::FailsBefore);
    assert!(matches!(test.pay(KEY, &payment(5)).await, Err(WalletError::Internal(_))));
    assert_eq!(test.state(), None);

    test.ledger.creation.set(Creation::Works);
    assert_eq!(test.pay(KEY, &payment(5)).await.unwrap().state, SendState::Broadcast);
    assert_eq!(test.created(), 1);
}

#[tokio::test]
async fn created_transaction_is_found_after_a_failure() {
    let mut test = Fixture::new();
    test.ledger.creation.set(Creation::FailsAfter);
    assert_eq!(test.pay(KEY, &payment(5)).await.unwrap().state, SendState::Broadcast);
    assert_eq!(test.created(), 1);
}

#[tokio::test]
async fn crash_after_creation_does_not_pay_twice() {
    let mut test = Fixture::new();
    // An earlier payment of the same amount must not be taken for the interrupted one
    test.pay("salary:e0:p1", &payment(5)).await.unwrap();
    lock(&test.store).begin_attempt(KEY, &payment(5), 1).unwrap();
    test.ledger.create(5).unwrap();
    assert_eq!(test.state(), Some(SendState::Creating));

    let repeated = test.pay(KEY, &payment(5)).await.unwrap();
    assert_eq!(repeated.txid, Some(txid(1).to_string()));
    assert_eq!(test.created(), 2);
    // The background task delivers it
    test.payments().rebroadcast(&mut FakeNetwork::default()).await.unwrap();
    assert_eq!(test.state(), Some(SendState::Broadcast));
}

#[tokio::test]
async fn crash_before_creation_frees_the_key() {
    let mut test = Fixture::new();
    lock(&test.store).begin_attempt(KEY, &payment(5), 1).unwrap();
    test.payments().settle_interrupted().unwrap();
    assert_eq!(test.state(), None);
    assert_eq!(test.pay(KEY, &payment(5)).await.unwrap().attempt, 1);
    assert_eq!(test.created(), 1);
}

#[tokio::test]
async fn undelivered_transaction_is_sent_again() {
    let mut test = Fixture::new();
    test.network.breaks_on_delivery = true;
    assert_eq!(test.pay(KEY, &payment(5)).await.unwrap().state, SendState::Creating);
    test.network.breaks_on_delivery = false;
    test.network.refuses = true;
    test.payments()
        .rebroadcast(&mut FakeNetwork { refuses: true, ..Default::default() })
        .await
        .unwrap();
    assert_eq!(test.state(), Some(SendState::Creating));

    let mut network = FakeNetwork::default();
    test.payments().rebroadcast(&mut network).await.unwrap();
    assert_eq!(test.state(), Some(SendState::Broadcast));
    // The node has it already, nothing is sent again
    test.payments().rebroadcast(&mut network).await.unwrap();
    test.ledger.mine(txid(0));
    test.payments().rebroadcast(&mut network).await.unwrap();
    assert_eq!((network.broadcasts, test.created()), (1, 1));
}

#[tokio::test]
async fn new_attempt_only_after_proven_expiry() {
    let mut test = Fixture::new();
    test.pay(KEY, &payment(5)).await.unwrap();

    // The expiry height has passed, the safety margin has not
    test.skip_blocks(EXPIRY_BLOCKS + 10);
    assert_eq!(test.pay(KEY, &payment(5)).await.unwrap().state, SendState::Broadcast);
    test.skip_blocks(1);
    test.ledger.is_behind.set(true);
    assert_eq!(test.state(), Some(SendState::Broadcast));
    test.ledger.is_behind.set(false);
    assert_eq!(test.state(), Some(SendState::Expired));
    let changed = test.pay(KEY, &payment(6)).await;
    assert!(matches!(changed, Err(WalletError::IdempotencyConflict)));
    assert_eq!(test.created(), 1);

    let second = test.pay(KEY, &payment(5)).await.unwrap();
    assert_eq!((second.attempt, second.state), (2, SendState::Broadcast));
    assert_eq!((second.txid, test.created()), (Some(txid(1).to_string()), 2));
}

#[tokio::test]
async fn mined_transaction_is_never_replaced() {
    let mut test = Fixture::new();
    test.pay(KEY, &payment(5)).await.unwrap();
    test.skip_blocks(EXPIRY_BLOCKS + 11);
    // The wallet has missed the block, but the network knows the truth
    test.network.mined.push(txid(0));
    assert!(matches!(test.pay(KEY, &payment(5)).await, Err(WalletError::Syncing)));
    test.network.is_down = true;
    assert!(matches!(test.pay(KEY, &payment(5)).await, Err(WalletError::NetworkUnavailable)));
    assert_eq!(test.created(), 1);
}

#[tokio::test]
async fn refused_second_attempt_keeps_the_first_one() {
    let mut test = Fixture::new();
    test.pay(KEY, &payment(5)).await.unwrap();
    test.skip_blocks(EXPIRY_BLOCKS + 11);
    test.ledger.creation.set(Creation::FailsBefore);
    assert!(test.pay(KEY, &payment(5)).await.is_err());
    let known = test.payments().find(KEY).unwrap().unwrap();
    assert_eq!((known.state, known.attempt), (SendState::Expired, 1));
}

#[test]
fn transaction_without_expiry_never_expires() {
    let attempt = Attempt {
        key: KEY.into(),
        number: 1,
        txid: Some(txid(0)),
        expiry_height: Some(0),
        accepted: true,
    };
    let progress = Progress { scanned_height: 5_000, is_synced: true };
    assert_eq!(state_of(&attempt, None, &progress), SendState::Broadcast);
}

#[test]
fn wrong_request_is_refused() {
    let long_memo = Payment { memo: "я".repeat(257), ..payment(5) };
    let zero_byte = Payment { memo: "a\0".into(), ..payment(5) };
    for wrong in [payment(0), long_memo, zero_byte] {
        assert!(matches!(check_request(KEY, &wrong), Err(WalletError::InvalidPayment)));
    }
    assert!(matches!(check_request("", &payment(5)), Err(WalletError::InvalidPayment)));
    assert!(matches!(check_request(KEY, &payment(5)), Err(WalletError::InvalidRecipient)));
}
