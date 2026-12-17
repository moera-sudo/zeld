// SPDX-License-Identifier: AGPL-3.0-or-later
// Checks of recipient addresses.
use serde::Serialize;
use zcash_keys::address::Address;
use zcash_protocol::consensus::{MAIN_NETWORK, TEST_NETWORK};

use crate::error::{Result, WalletError};

#[derive(Debug, Default, PartialEq, Serialize)]
pub struct AddressInfo {
    pub valid: bool,
    pub network: Option<&'static str>,
    pub has_orchard: bool,
}

pub fn inspect(address: &str) -> AddressInfo {
    let testnet = Address::decode(&TEST_NETWORK, address).map(|address| ("testnet", address));
    let mainnet = || Address::decode(&MAIN_NETWORK, address).map(|address| ("mainnet", address));
    let Some((network, address)) = testnet.or_else(mainnet) else {
        return AddressInfo::default();
    };
    let has_orchard = matches!(address, Address::Unified(address) if address.has_orchard());
    AddressInfo { valid: true, network: Some(network), has_orchard }
}

pub fn require_recipient(address: &str) -> Result<()> {
    let info = inspect(address);
    if info.network != Some("testnet") || !info.has_orchard {
        return Err(WalletError::InvalidRecipient);
    }
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;

    const TRANSPARENT: &str = "tmEZhbWHTpdKMw5it8YDspUXSMGQyFwovpU";

    #[test]
    fn transparent_address_has_no_orchard() {
        let info = inspect(TRANSPARENT);
        assert!(info.valid && !info.has_orchard);
        assert!(matches!(require_recipient(TRANSPARENT), Err(WalletError::InvalidRecipient)));
        assert_eq!(inspect("garbage"), AddressInfo::default());
    }
}
