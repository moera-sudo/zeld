// SPDX-License-Identifier: AGPL-3.0-or-later
// Settings of the service. Values come from the environment, otherwise the default is used.
use std::{env, num::NonZeroU32, num::NonZeroUsize, path::PathBuf, str::FromStr, time::Duration};

use secrecy::SecretString;
use zcash_client_backend::data_api::wallet::ConfirmationsPolicy;

pub struct Config {
    /// Shared secret between the API and this service
    pub token: SecretString,
    pub listen: String,
    pub data_dir: PathBuf,
    pub lightwalletd_url: String,
    pub sync_interval: Duration,
    /// How many blocks make money spendable: our own change and payments from others
    pub confirmations: ConfirmationsPolicy,
    /// The change is split into several notes, so payouts do not wait for each other
    pub target_notes: NonZeroUsize,
    pub min_note_zat: u64,
}

impl Config {
    pub fn from_env() -> Result<Self, String> {
        let token = env::var("WALLET_TOKEN").unwrap_or_default();
        if token.len() < 32 {
            return Err("WALLET_TOKEN must have at least 32 characters".into());
        }
        let trusted: NonZeroU32 = read("WALLET_TRUSTED_CONFIRMATIONS", "3")?;
        let untrusted: NonZeroU32 = read("WALLET_UNTRUSTED_CONFIRMATIONS", "10")?;
        Ok(Self {
            token: SecretString::new(token),
            listen: read("WALLET_LISTEN", "127.0.0.1:8080")?,
            data_dir: read("WALLET_DATA_DIR", "data")?,
            lightwalletd_url: read("LIGHTWALLETD_URL", "https://testnet.zec.rocks:443")?,
            sync_interval: Duration::from_secs(read("WALLET_SYNC_SECONDS", "10")?),
            confirmations: ConfirmationsPolicy::new(trusted, untrusted).map_err(
                |_| "WALLET_TRUSTED_CONFIRMATIONS must not exceed WALLET_UNTRUSTED_CONFIRMATIONS",
            )?,
            target_notes: read("WALLET_TARGET_NOTES", "8")?,
            min_note_zat: read("WALLET_MIN_NOTE_ZAT", "1000000")?,
        })
    }
}

/// The data folder alone, for commands that do not start the service.
pub fn data_dir_from_env() -> Result<PathBuf, String> {
    read("WALLET_DATA_DIR", "data")
}

fn read<T: FromStr>(name: &str, default: &str) -> Result<T, String> {
    let value = env::var(name).ok().filter(|value| !value.is_empty());
    value.as_deref().unwrap_or(default).parse().map_err(|_| format!("{name} has a wrong value"))
}
