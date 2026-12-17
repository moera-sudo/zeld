// SPDX-License-Identifier: AGPL-3.0-or-later
// zeld-wallet: keeps the keys of the company and sends shielded payments. Testnet only.
mod address;
mod api;
mod block_cache;
mod chain_db;
mod config;
mod error;
mod keystore;
mod network;
mod payment;
mod proposal;
mod recovery;
mod setup;
mod store;
mod sync;
mod transaction;
mod wallet;

use std::sync::Arc;

use tokio::{
    net::TcpListener,
    signal::unix::{SignalKind, signal},
};
use tracing::{error, info};
use tracing_subscriber::EnvFilter;

#[tokio::main]
async fn main() {
    // Libraries log amounts and transaction details on lower levels, so only our own logs are verbose
    let filter = EnvFilter::try_from_env("WALLET_LOG")
        .unwrap_or_else(|_| EnvFilter::new("warn,zeld_wallet=info"));
    tracing_subscriber::fmt().with_env_filter(filter).init();

    if let Err(cause) = run().await {
        error!("The wallet service has stopped: {cause}");
        std::process::exit(1);
    }
}

async fn run() -> Result<(), Box<dyn std::error::Error>> {
    let config = config::Config::from_env()?;
    let listener = TcpListener::bind(&config.listen).await?;
    info!("zeld-wallet listens on {}, network: testnet", config.listen);

    let wallet = Arc::new(wallet::Wallet::open(config)?);
    sync::start(wallet.clone())?;
    let server = axum::serve(listener, api::router(wallet.clone()));
    server.with_graceful_shutdown(shutdown_signal()).await?;

    // A payment that is being created must be finished and saved
    let _finished = wallet.writer.lock().await;
    info!("zeld-wallet has stopped");
    Ok(())
}

async fn shutdown_signal() {
    let mut terminate = signal(SignalKind::terminate()).expect("signal handlers are available");
    tokio::select! {
        _ = terminate.recv() => {}
        _ = tokio::signal::ctrl_c() => {}
    }
}

/// A new empty folder for one test.
#[cfg(test)]
fn test_dir() -> std::path::PathBuf {
    let dir = std::env::temp_dir().join(format!("zeld-wallet-{}", uuid::Uuid::new_v4()));
    std::fs::create_dir_all(&dir).unwrap();
    dir
}
