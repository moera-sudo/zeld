// SPDX-License-Identifier: AGPL-3.0-or-later
// The seed phrase on disk, encrypted with the wallet password in the age format (scrypt).
use std::{
    fs::{self, OpenOptions},
    io::{ErrorKind, Write},
    os::unix::fs::OpenOptionsExt,
    path::Path,
};

use age::{DecryptError, scrypt};
use bip0039::{Count, English, Mnemonic};
use secrecy::{ExposeSecret, SecretString, SecretVec};
use zeroize::Zeroize;

use crate::error::{Result, WalletError};

pub fn generate_phrase() -> SecretString {
    SecretString::new(Mnemonic::<English>::generate(Count::Words24).phrase().to_owned())
}

pub fn check_phrase(phrase: &SecretString) -> Result<()> {
    parse(phrase).map(|_| ())
}

pub fn derive_seed(phrase: &SecretString) -> Result<SecretVec<u8>> {
    let mut seed = parse(phrase)?.to_seed("");
    let secret = SecretVec::new(seed.to_vec());
    seed.zeroize();
    Ok(secret)
}

fn parse(phrase: &SecretString) -> Result<Mnemonic<English>> {
    Mnemonic::from_phrase(phrase.expose_secret()).map_err(|_| WalletError::InvalidSeed)
}

/// Encryption is slow on purpose, call it outside of async code.
pub fn save(path: &Path, phrase: &SecretString, password: &SecretString) -> Result<()> {
    let recipient = scrypt::Recipient::new(passphrase(password));
    let encrypted = age::encrypt(&recipient, phrase.expose_secret().as_bytes())
        .map_err(|cause| WalletError::internal("seed encryption", cause))?;
    write_private(path, &encrypted).map_err(|cause| WalletError::internal("seed file", cause))
}

pub fn load(path: &Path, password: &SecretString) -> Result<SecretString> {
    let encrypted = fs::read(path).map_err(|cause| match cause.kind() {
        ErrorKind::NotFound => WalletError::NotInitialized,
        _ => WalletError::internal("seed file", cause),
    })?;
    let identity = scrypt::Identity::new(passphrase(password));
    let decrypted = age::decrypt(&identity, &encrypted).map_err(|cause| match cause {
        DecryptError::DecryptionFailed
        | DecryptError::KeyDecryptionFailed
        | DecryptError::NoMatchingKeys => WalletError::WrongPassword,
        other => WalletError::internal("seed decryption", other),
    })?;
    String::from_utf8(decrypted)
        .map(SecretString::new)
        .map_err(|_| WalletError::Internal("the seed file is damaged".into()))
}

fn passphrase(password: &SecretString) -> age::secrecy::SecretString {
    age::secrecy::SecretString::from(password.expose_secret().clone())
}

/// A crash in the middle must not leave a half-written seed.
fn write_private(path: &Path, content: &[u8]) -> std::io::Result<()> {
    let temporary = path.with_extension("tmp");
    let mut options = OpenOptions::new();
    let mut file = options.write(true).create(true).truncate(true).mode(0o600).open(&temporary)?;
    file.write_all(content)?;
    file.sync_all()?;
    fs::rename(temporary, path)
}

#[cfg(test)]
mod tests {
    use super::*;

    fn secret(text: &str) -> SecretString {
        SecretString::new(text.to_owned())
    }

    #[test]
    fn seed_is_encrypted_and_needs_the_password() {
        let dir = crate::test_dir();
        let path = dir.join("seed.age");
        let phrase = generate_phrase();
        assert!(matches!(load(&path, &secret("any")), Err(WalletError::NotInitialized)));

        save(&path, &phrase, &secret("right password")).unwrap();
        let content = fs::read(&path).unwrap();
        let first_word = phrase.expose_secret().split(' ').next().unwrap();
        assert!(!String::from_utf8_lossy(&content).contains(first_word));

        let loaded = load(&path, &secret("right password")).unwrap();
        assert_eq!(loaded.expose_secret(), phrase.expose_secret());
        assert!(matches!(load(&path, &secret("wrong")), Err(WalletError::WrongPassword)));
        fs::remove_dir_all(dir).unwrap();
    }

    #[test]
    fn phrase_checksum_is_verified() {
        assert_eq!(generate_phrase().expose_secret().split(' ').count(), 24);
        check_phrase(&generate_phrase()).unwrap();
        for wrong in ["too short", &["abandon"; 24].join(" ")] {
            assert!(matches!(check_phrase(&secret(wrong)), Err(WalletError::InvalidSeed)));
        }
    }
}
