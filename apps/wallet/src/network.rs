// SPDX-License-Identifier: AGPL-3.0-or-later
// Connection to lightwalletd, the light server of the Zcash network.
use std::time::Duration;

use tonic::{
    Code,
    transport::{Channel, ClientTlsConfig, Endpoint},
};
use tracing::warn;
use zcash_client_backend::{
    data_api::AccountBirthday,
    proto::service::{
        BlockId, ChainSpec, Empty, RawTransaction, TxFilter,
        compact_tx_streamer_client::CompactTxStreamerClient,
    },
};
use zcash_protocol::{
    TxId,
    consensus::{BlockHeight, NetworkUpgrade, Parameters, TEST_NETWORK},
};

use crate::{
    error::{Result, WalletError},
    payment::{Network, Presence},
};

pub type Client = CompactTxStreamerClient<Channel>;

/// A new wallet starts a little earlier than the last block, so a small reorganization is harmless.
const BIRTHDAY_MARGIN: u32 = 100;

/// Connects on the first use. After an error call `reset`, and the next use connects again.
pub struct Connection {
    url: String,
    client: Option<Client>,
}

impl Connection {
    pub fn new(url: &str) -> Self {
        Self { url: url.to_owned(), client: None }
    }

    pub fn reset(&mut self) {
        self.client = None;
    }

    pub async fn client(&mut self) -> Result<&mut Client> {
        let client = match self.client.take() {
            Some(client) => client,
            None => open(&self.url).await?,
        };
        Ok(self.client.insert(client))
    }
}

impl Network for Connection {
    async fn connect(&mut self) -> Result<()> {
        self.client().await.map(|_| ())
    }

    async fn presence(&mut self, txid: &TxId) -> Result<Presence> {
        let found = find_transaction(self.client().await?, *txid).await?;
        Ok(match found.as_ref().map(mined_height) {
            None => Presence::Unknown,
            Some(None) => Presence::Waiting,
            Some(Some(_)) => Presence::Mined,
        })
    }

    async fn broadcast(&mut self, data: Vec<u8>) -> Result<bool> {
        let request = RawTransaction { data, height: 0 };
        let response = self.client().await?.send_transaction(request).await;
        let response = response.map_err(unavailable)?.into_inner();
        if response.error_code != 0 {
            warn!("The node did not accept a transaction: code {}", response.error_code);
        }
        Ok(response.error_code == 0)
    }
}

async fn open(url: &str) -> Result<Client> {
    let endpoint = Endpoint::from_shared(url.to_owned())
        .and_then(|endpoint| {
            let endpoint = endpoint
                .connect_timeout(Duration::from_secs(10))
                .timeout(Duration::from_secs(60))
                .http2_keep_alive_interval(Duration::from_secs(20));
            if url.starts_with("https://") {
                endpoint.tls_config(ClientTlsConfig::new().with_webpki_roots())
            } else {
                Ok(endpoint)
            }
        })
        .map_err(|cause| WalletError::internal("LIGHTWALLETD_URL", cause))?;
    let channel = endpoint.connect().await.map_err(|cause| {
        warn!("lightwalletd is not reachable: {cause}");
        WalletError::NetworkUnavailable
    })?;
    let mut client = CompactTxStreamerClient::new(channel);

    // !Critically dangerous: never work with a mainnet server
    let info = client.get_lightd_info(Empty {}).await.map_err(unavailable)?.into_inner();
    if info.chain_name != "test" {
        return Err(WalletError::Internal("the lightwalletd server is not for testnet".into()));
    }
    Ok(client)
}

pub async fn latest_height(client: &mut Client) -> Result<u32> {
    Ok(latest_block(client).await?.0)
}

/// Height and hash of the last block.
pub async fn latest_block(client: &mut Client) -> Result<(u32, Vec<u8>)> {
    let request = ChainSpec::default();
    let block = client.get_latest_block(request).await.map_err(unavailable)?.into_inner();
    let height = u32::try_from(block.height)
        .map_err(|_| WalletError::Internal("lightwalletd returned a wrong height".into()))?;
    Ok((height, block.hash))
}

/// lightwalletd returns 0 for the mempool and a huge number for an abandoned chain.
pub fn mined_height(transaction: &RawTransaction) -> Option<u32> {
    u32::try_from(transaction.height).ok().filter(|height| *height > 0)
}

/// Where the scanning starts. Without a height it is a new wallet, so it starts from now.
pub async fn load_birthday(client: &mut Client, height: Option<u32>) -> Result<AccountBirthday> {
    let chain_tip = latest_height(client).await?;
    // The state before the birthday block is needed, and there is none before Sapling
    let first = TEST_NETWORK.activation_height(NetworkUpgrade::Sapling).map_or(1, u32::from) + 1;
    let birthday = height.unwrap_or(chain_tip.saturating_sub(BIRTHDAY_MARGIN));
    let request = BlockId { height: u64::from(birthday.clamp(first, chain_tip) - 1), hash: vec![] };
    let tree_state = client.get_tree_state(request).await.map_err(unavailable)?.into_inner();
    let recover_until = height.map(|_| BlockHeight::from_u32(chain_tip));
    AccountBirthday::from_treestate(tree_state, recover_until)
        .map_err(|_| WalletError::Internal("lightwalletd returned a wrong tree state".into()))
}

/// Find a transaction in a block or in the mempool.
pub async fn find_transaction(client: &mut Client, txid: TxId) -> Result<Option<RawTransaction>> {
    let request = TxFilter { hash: txid.as_ref().to_vec(), ..Default::default() };
    match client.get_transaction(request).await {
        Ok(response) => Ok(Some(response.into_inner())),
        Err(status) if status.code() == Code::NotFound => Ok(None),
        Err(status) => Err(unavailable(status)),
    }
}

fn unavailable(status: tonic::Status) -> WalletError {
    warn!("lightwalletd request failed: {:?}", status.code());
    WalletError::NetworkUnavailable
}
