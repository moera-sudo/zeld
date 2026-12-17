// SPDX-License-Identifier: AGPL-3.0-or-later
// First start: a new wallet, the proof that the seed phrase is written down, or an import.
use std::collections::HashMap;

use secrecy::{ExposeSecret, SecretString};
use tracing::info;
use uuid::Uuid;

use crate::{
    chain_db,
    error::{Result, WalletError},
    keystore,
    network::{self, Connection},
    wallet::Wallet,
};

pub struct NewWallet {
    pub account_id: Uuid,
    pub birthday_height: u32,
}

impl Wallet {
    pub async fn create(&self, password: SecretString) -> Result<(NewWallet, SecretString)> {
        let phrase = keystore::generate_phrase();
        let wallet = self.replace_account(&phrase, &password, None, false).await?;
        info!("A new wallet has been created, waiting for the seed phrase confirmation");
        Ok((wallet, phrase))
    }

    /// The owner has the seed phrase already, so there is nothing to confirm.
    pub async fn import(
        &self,
        phrase: SecretString,
        password: SecretString,
        birthday: Option<u32>,
    ) -> Result<NewWallet> {
        keystore::check_phrase(&phrase)?;
        let birthday = Some(birthday.unwrap_or(0));
        let wallet = self.replace_account(&phrase, &password, birthday, true).await?;
        info!("The wallet has been imported");
        Ok(wallet)
    }

    /// A wallet without a confirmed seed phrase has no address, so it can be replaced safely.
    async fn replace_account(
        &self,
        phrase: &SecretString,
        password: &SecretString,
        birthday_height: Option<u32>,
        is_seed_confirmed: bool,
    ) -> Result<NewWallet> {
        let _writer = self.writer.lock().await;
        if self.store().is_seed_confirmed()? {
            return Err(WalletError::AlreadyExists);
        }
        let mut connection = Connection::new(&self.config.lightwalletd_url);
        let birthday = network::load_birthday(connection.client().await?, birthday_height).await?;

        // The old account goes first, so a crash never leaves it together with a new seed
        chain_db::remove(&self.chain_path)?;
        self.forget_phrase();
        let account_id = tokio::task::block_in_place(|| {
            keystore::save(&self.seed_path, phrase, password)?;
            let seed = keystore::derive_seed(phrase)?;
            chain_db::create_account(&self.chain_path, &seed, &birthday)
        })?;
        if is_seed_confirmed {
            self.store().confirm_seed()?;
        }
        self.remember_phrase(phrase.clone());
        Ok(NewWallet { account_id, birthday_height: birthday.height().into() })
    }

    pub async fn confirm_seed(&self, words: &HashMap<usize, SecretString>) -> Result<()> {
        // Another request must not replace the wallet between the check and the confirmation
        let _writer = self.writer.lock().await;
        self.require_account()?;
        if self.store().is_seed_confirmed()? {
            return Ok(());
        }
        let phrase = self.unlocked_phrase()?;
        let seed: Vec<&str> = phrase.expose_secret().split(' ').collect();
        let is_right = |(position, word): (&usize, &SecretString)| {
            let expected = position.checked_sub(1).and_then(|index| seed.get(index));
            expected == Some(&word.expose_secret().as_str())
        };
        if words.is_empty() || !words.iter().all(is_right) {
            return Err(WalletError::WrongSeedWords);
        }
        self.store().confirm_seed()?;
        info!("The seed phrase has been confirmed");
        Ok(())
    }
}
