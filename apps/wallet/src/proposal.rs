// SPDX-License-Identifier: AGPL-3.0-or-later
// Choosing notes and the fee for a payment. The rules themselves are in the Zcash library.
use std::{convert::Infallible, fmt::Debug};

use uuid::Uuid;
use zcash_client_backend::{
    data_api::{
        error::Error as ProposalError,
        wallet::{
            input_selection::{GreedyInputSelector, SpendPolicy},
            propose_transfer,
        },
    },
    fees::{
        ChangeError, DustOutputPolicy, SplitPolicy, StandardFeeRule,
        standard::MultiOutputChangeStrategy,
    },
    proposal::Proposal,
};
use zcash_client_sqlite::{AccountUuid, ReceivedNoteId};
use zcash_protocol::{
    ShieldedPool,
    consensus::TEST_NETWORK,
    memo::{Memo, MemoBytes},
    value::Zatoshis,
};
use zip321::TransactionRequest;

use crate::{
    address,
    chain_db::{self, ChainDb, db_error},
    config::Config,
    error::{Result, WalletError},
    store::Payment,
    wallet::Wallet,
};

pub type TransferProposal = Proposal<StandardFeeRule, ReceivedNoteId>;

pub fn estimate_fee(wallet: &Wallet, account: &str, to: String, amount_zat: u64) -> Result<u64> {
    let account = wallet.find_account(account)?;
    address::require_recipient(&to)?;
    let payment = Payment { to, amount_zat, memo: String::new() };
    let request = transfer_request(&payment)?;
    let mut db = chain_db::open(&wallet.chain_path)?;
    match propose_request(&wallet.config, &mut db, account, request) {
        Ok(proposal) => {
            Ok(proposal.steps().iter().map(|step| step.balance().fee_required().into_u64()).sum())
        }
        // Without enough money the library still tells how much the payment needs with the fee
        Err(Refusal::NotEnough { required }) => Ok(required.saturating_sub(amount_zat)),
        Err(Refusal::Other(cause)) => Err(cause),
    }
}

pub fn propose(
    config: &Config,
    db: &mut ChainDb,
    account: Uuid,
    payment: &Payment,
) -> Result<TransferProposal> {
    let request = transfer_request(payment)?;
    match propose_request(config, db, account, request) {
        Ok(proposal) => Ok(proposal),
        Err(Refusal::Other(cause)) => Err(cause),
        Err(Refusal::NotEnough { required }) => {
            let balance = chain_db::balance(db, account, config.confirmations)?;
            let total = balance.spendable_zat + balance.pending_zat;
            Err(if total >= required {
                WalletError::FundsPending
            } else {
                WalletError::InsufficientFunds
            })
        }
    }
}

enum Refusal {
    NotEnough { required: u64 },
    Other(WalletError),
}

fn propose_request(
    config: &Config,
    db: &mut ChainDb,
    account: Uuid,
    request: TransactionRequest,
) -> std::result::Result<TransferProposal, Refusal> {
    let min_note = Zatoshis::from_u64(config.min_note_zat)
        .map_err(|cause| Refusal::Other(db_error("WALLET_MIN_NOTE_ZAT", &cause)))?;
    let change_strategy = MultiOutputChangeStrategy::new(
        StandardFeeRule::Zip317,
        None,
        ShieldedPool::Orchard,
        DustOutputPolicy::default(),
        SplitPolicy::with_min_output_value(config.target_notes, min_note),
    );
    propose_transfer::<_, _, _, _, Infallible>(
        db,
        &TEST_NETWORK,
        AccountUuid::from_uuid(account),
        &GreedyInputSelector::new(),
        &change_strategy,
        request,
        config.confirmations,
        &SpendPolicy::default(),
        None,
        None,
    )
    .map_err(refusal)
}

fn refusal<D, T, S, F, C, N>(cause: ProposalError<D, T, S, F, C, N>) -> Refusal
where
    ProposalError<D, T, S, F, C, N>: Debug,
{
    match cause {
        ProposalError::InsufficientFunds { required, .. }
        | ProposalError::Change(ChangeError::InsufficientFunds { required, .. }) => {
            Refusal::NotEnough { required: required.into_u64() }
        }
        ProposalError::ScanRequired => Refusal::Other(WalletError::Syncing),
        other => Refusal::Other(db_error("proposal", &other)),
    }
}

fn transfer_request(payment: &Payment) -> Result<TransactionRequest> {
    let invalid = |_| WalletError::InvalidPayment;
    let memo = match payment.memo.as_str() {
        "" => None,
        text => {
            Some(MemoBytes::from(text.parse::<Memo>().map_err(|_| WalletError::InvalidPayment)?))
        }
    };
    let payment = zip321::Payment::new(
        payment.to.parse().map_err(|_| WalletError::InvalidRecipient)?,
        Some(Zatoshis::from_u64(payment.amount_zat).map_err(invalid)?),
        memo,
        None,
        None,
        vec![],
    )
    .map_err(|_| WalletError::InvalidPayment)?;
    TransactionRequest::new(vec![payment]).map_err(|_| WalletError::InvalidPayment)
}
