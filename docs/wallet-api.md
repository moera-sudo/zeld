# Wallet contract

The API talks to the wallet only through `WalletClient` (`apps/api/src/wallet/client.py`).
`WALLET_BACKEND=mock` simulates the chain in memory, `http` calls the `zeld-wallet` service.
`apps/api/tests/wallet/test_contract.py` checks the mock directly and through HTTP. `make test-testnet` checks the
real service, where blocks and deposits cannot be simulated.

A wallet whose seed phrase is not confirmed has no address and can be replaced by another `POST /v1/wallet` or
`/v1/wallet/import`. After the confirmation both return `wallet_already_exists`.

## Using it in a feature

```python
from src.dependencies import get_wallet
from src.wallet.client import WalletClient

async def endpoint(wallet: WalletClient = Depends(get_wallet)): ...
```

- All amounts are integers in zatoshi, 1 ZEC = 100,000,000 zatoshi. Never use floats.
- Salary payouts must go through the `payouts` feature, not through `wallet.send` directly.
- `get_balance` separates `spendable_zat` from `pending_zat`. Change needs 3 confirmations, incoming money needs 10.

## Sending money safely

`send` pays at most once per `idempotency_key`.

| Situation | Result |
|---|---|
| Same key, same data | The existing result, no new transaction |
| Same key, other data | `idempotency_conflict` |
| Refused before a transaction exists | Error, the key stays free |
| State `expired`, same data | A new transaction, `attempt` grows by one |

Every `WalletError` has `outcome_unknown`. When it is `True` (`wallet_timeout`, `wallet_protocol_error`), the money
may have left: call `get_send_by_key`, or repeat `send` with exactly the same data. Never change the amount or the key.

States: `creating`, `broadcast`, `mined`, `expired`. `expired` is reported only when the wallet is synchronized, the
transaction is in no block, and 10 blocks have passed after its expiry height.

## HTTP API of zeld-wallet

Every request carries `Authorization: Bearer <WALLET_TOKEN>`. The port is never published outside the Docker network.
Errors are `{"code": "...", "message": "..."}`; codes are listed in `apps/api/src/wallet/exceptions.py`.

| Method and path | Request | Response |
|---|---|---|
| `GET /v1/status` | | `WalletStatus` |
| `POST /v1/wallet` | `password` | `account_id`, `seed_phrase`, `birthday_height` |
| `POST /v1/wallet/confirm-seed` | `words`: position from 1 to word | 204 |
| `POST /v1/wallet/import` | `seed_phrase`, `password`, `birthday_height` or null | `account_id` |
| `POST /v1/wallet/unlock` | `password` | 204 |
| `POST /v1/wallet/lock` | | 204 |
| `GET /v1/accounts/{id}/address` | | `address` |
| `GET /v1/accounts/{id}/balance` | | `spendable_zat`, `pending_zat` |
| `GET /v1/accounts/{id}/incoming` | `since_height` | list of `txid`, `amount_zat`, `memo`, `height` |
| `POST /v1/accounts/{id}/fee` | `to`, `amount_zat` | `fee_zat` |
| `POST /v1/accounts/{id}/sends` | `to`, `amount_zat`, `memo`, `idempotency_key` | `SendResult` |
| `GET /v1/sends` | `idempotency_key` | `SendResult` or `null` |
| `GET /v1/transactions/{txid}/memo` | | `memo` or null |
| `POST /v1/addresses/validate` | `address` | `valid`, `network`, `has_orchard` |

`apps/api/tests/wallet/fake_server.py` is a runnable reference of this table.

## Inside zeld-wallet

Source: `apps/wallet`, one module for each job.

| Module | Job |
|---|---|
| `api.rs` | HTTP endpoints and the token check |
| `setup.rs` | Creation, seed confirmation and import |
| `wallet.rs` | State of the service: unlocking, status and reading |
| `keystore.rs` | Seed phrase encrypted with the wallet password (age, scrypt) |
| `address.rs` | Checks of recipient addresses |
| `payment.rs` | The order of steps that protects from double sending |
| `recovery.rs` | What happens to payments after a crash, repeated delivery |
| `proposal.rs` | Choice of notes and the fee |
| `transaction.rs` | Signs and stores transactions with the Zcash library |
| `store.rs` | Record of payments and their attempts, `zeld.sqlite` |
| `chain_db.rs` | Database of the Zcash library, `wallet.sqlite` |
| `sync.rs`, `block_cache.rs` | Background synchronization |
| `network.rs` | lightwalletd requests, refuses any network except testnet |
| `snapshot.rs` | `zeld-wallet snapshot create\|restore\|remove` for `zeld backup` and `zeld restore` |

A snapshot is taken by the running service with `VACUUM INTO`, so a backup neither stops nor locks the wallet.
`zeld backup` dumps the API database first and takes the snapshot second: the wallet copy is always newer, so a
restored Zeld finds every payout the database knows in the wallet record and never sends it twice.

`payment.rs` and `recovery.rs` do not depend on the Zcash library or the network. They use the `Ledger` and `Network`
traits, so `payment_tests.rs` checks crashes, expiry and repeats with simulated ones.

How a payment survives a crash: the record is saved before the transaction is created. After a restart the service
looks for a created transaction without a record. If there is one, it belongs to the interrupted payment and is
delivered. If there is none, the key becomes free and the payment can be repeated.

`wallet.sqlite` is not encrypted. Whoever reads it sees the payment history, but cannot spend money.

## Mock wallet

- Starts with 10 TAZ after creation and adds a block every 5 seconds, so a payment confirms quickly.
- State is kept in a file. After a restart the wallet is locked, like the real one.
- After recreating the database delete the state too, `apps/api/.mock-wallet.json` locally. Otherwise the setup wizard
  finds the old wallet and skips its creation.
- Addresses are checked by prefix only. Real checksums are verified by `zeld-wallet`.
- `POST /api/dev/wallet/deposit`, `/mine` and `/faults` simulate a top-up, new blocks and failures. They exist only with
  `WALLET_BACKEND=mock`, which is refused when `ENVIRONMENT=production`.
