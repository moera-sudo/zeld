# Security

Zeld pays salaries, so it is built around two promises: **nobody outside the company learns who earns what**, and **the money of the company can only leave its wallet as an approved payout**. This document explains how Zeld keeps them, where it does not, and how you can check every claim yourself.

As a part of the hackathon, Zeld runs on **Zcash testnet** only. Mainnet is switched off in the code, see [Testnet only](#testnet-only).

## Is the `zeld` command-line utility safe to run?

Short answer: Yes, the `zeld` command-line utility written in Go is just a convenient launcher for prod. Here is what it does and how to check it.

### What `zeld` does

- It runs `docker compose` in **one folder**: `/opt/zeld` with `sudo`, or `~/zeld` without it. It writes only there, plus a systemd timer if you turn on `zeld autobackup`.
- It talks to **two hosts only**: `api.github.com` and `github.com`, to download the release `docker-compose.yml` and to find the latest version. The Docker images come from `ghcr.io/moera-sudo` through Docker itself.
- It **never reads** anything outside its folder: no wallet files, browser data or SSH keys. It never asks for a seed phrase. A seed is only typed in the web wizard, and only if you choose to import a wallet.
- It is open source: about 2,800 lines of Go in [`cli/`](cli). Its only direct dependency is [age](https://github.com/FiloSottile/age), used to encrypt backups.

### Zeld cannot touch your real money

- **The wallet is a new one.** The setup wizard creates a fresh wallet for the company. Zeld does not need your personal wallet: an employee gives only a *receiving* address, and nobody can spend from an address.
- **Mainnet is impossible.** The wallet is compiled for testnet: its database type is fixed to `TestNetwork` and it refuses any lightwalletd server that is not testnet. The API accepts only `testnet` as the network and rejects mainnet addresses. Even a seed that holds real ZEC gives only testnet accounts here, because Zcash derives different keys for each network (ZIP 32 coin types).
- **Still, never import a seed that holds real funds** into any test software, Zeld included. Create a new testnet wallet in the wizard, it takes a minute.

### How to check it yourself

1. **Check the download.** Every release has `SHA256SUMS`. Keep the original file name while checking:
   ```bash
   curl -fLO https://github.com/moera-sudo/zeld/releases/latest/download/zeld-linux-amd64
   curl -fLO https://github.com/moera-sudo/zeld/releases/latest/download/SHA256SUMS
   sha256sum --ignore-missing -c SHA256SUMS     # zeld-linux-amd64: OK
   ```
   On macOS use `shasum -a 256 --ignore-missing -c SHA256SUMS`.
2. **See how it was built.** Release files and images are built by GitHub Actions from the tagged commit, never on a developer's laptop: [`.github/workflows/release.yml`](.github/workflows/release.yml). The build logs are public on the Actions tab.
3. **Build it yourself instead.** Skip our binaries and images completely:
   ```bash
   git clone https://github.com/moera-sudo/zeld.git && cd zeld
   git checkout v0.4.0
   cd cli && go build -o zeld .    # the command-line utility from source
   cd .. && make up                # or the whole app: every Zeld image is built locally from source
   ```
4. **Read what it can reach.** All network addresses in the command-line utility and in the API, in one command each:
   ```bash
   grep -rhoE "https?://[a-zA-Z0-9./_-]+" cli/*.go | sort -u
   grep -rn "httpx.AsyncClient" apps/api/src
   ```
5. **Watch it run.** After `zeld install`, `docker compose ps` in the installation folder shows that only Caddy publishes ports (80 and 443). The database and the wallet have none. `sudo ss -tnp` shows the outgoing connections listed in [Network](#network).

## Threat model

### What Zeld protects

| Asset | Why it matters |
|---|---|
| The spending key (seed phrase) | Whoever has it can empty the company wallet |
| Salaries, bonuses, addresses, names | Private data of employees |
| The payout history | Shows who works for the company and how much they earn |
| Income certificates | A bank relies on them, a forged one is fraud |

### Who Zeld trusts

- **The server and its administrator.** Zeld is self-hosted: the company runs it on its own machine, and there is no Zeld service in between. Whoever has root on that machine is trusted.
- **The accountant.** The accountant sees the whole company and approves payouts. Dangerous actions ask for the password again.
- **The libraries:** librustzcash, age, argon2, cryptography and the Rust, Python and Go standard libraries.

### Who Zeld defends against, and how

| Attacker | What they could try | What stops them |
|---|---|---|
| **Anyone watching the blockchain** | Read salaries, recipients, memos | Every payout is a shielded transaction to an Orchard receiver. Amount, recipient and memo are encrypted on chain. |
| **An outsider on the network** | Read or change traffic, steal a session | HTTPS through Caddy (Let's Encrypt, or its own certificate on an IP install). The refresh token is in an `HttpOnly`, `Secure`, `SameSite=Strict` cookie; the access token lives in memory only. |
| **Someone guessing passwords** | Sign in as the accountant | argon2id hashes. Failed sign-ins lock the login for a growing time, and unknown logins are counted the same way, so they cannot be told apart. |
| **An employee** | See colleagues' salaries or act as the accountant | Every endpoint checks the role and the owner of the data, and tests cover it. An employee sees only their own payouts. |
| **A dismissed employee** | Keep using an open session | Each request checks the session in the database, so dismissal and sign-out work at once, not when the token expires. |
| **Someone with the employee's invite link** | Take over the account | The link lives 5 minutes and works once. Its token is after `#`, so it never reaches server logs. |
| **Someone who changes an employee's address or ZNS name** | Redirect a salary | A new address is accepted only after a test transfer with a code in the memo, which only the address owner can read. A ZNS change pauses payouts until that check. Approved periods pay to the address checked at approval. |
| **A failure in the middle of a payment** | Pay a salary twice | Each payout has a unique key, and the wallet records it before building the transaction. A payout with an unknown outcome is not sent again until the wallet proves the earlier transaction expired. |
| **Someone who steals a database dump or a backup** | Read salaries, addresses and names | Sensitive fields are encrypted before they reach the database. The key is in `.env`, not in the database. Backups made by `zeld backup` are encrypted with a password. |
| **Someone who forges an income certificate** | Show a bank a fake salary | Certificates are signed with Ed25519. Changing one character breaks the signature, and the bank can compare the payslip hash with the memo on the chain. |

### What Zeld does not defend against

- **Root on the server.** While the wallet is unlocked, the seed is in the wallet process's memory and root can read it there. Even when the wallet is locked, root can change the containers and catch the wallet password at the next unlock. Root can also read everything else: `wallet.db` and, with `.env`, the encrypted fields. Two-person approval with FROST would stop root from spending alone, since the server would hold only one share of the key, see [Future work](#future-work). It would not hide the data.
- **A malicious accountant.** The accountant can pay anyone. Every action goes to the journal, but the journal does not stop it.
- **A stolen employee device.** Whoever has the employee's signed-in browser or wallet sees what the employee sees.
- **Lost secrets.** If `.env` is lost and there is no backup, the encrypted fields cannot be read. If the seed phrase and the wallet password are both lost, the funds are lost.

## Who sees what

| | Amounts | Recipients' addresses | Names | Memos | Seed phrase |
|---|---|---|---|---|---|
| **Blockchain observer** | No | No | No | No | No |
| **lightwalletd operator** | No | No | No | No | No (it sees the server's IP and when it syncs) |
| **ZNS indexer** | No | No | No | No | No (Zeld downloads the list of names and searches it locally) |
| **CoinGecko** | No | No | No | No | No (it is asked only for the ZEC price) |
| **Employee** | Own only | Own only | Own only | Own only | No |
| **Bank with a certificate** | What the employee hands over | — | Of that employee | The memo of that payment | No |
| **Accountant** | Whole company | Whole company | Whole company | Whole company | Only at wallet creation, written down on paper |
| **Server administrator (root)** | Yes, with `.env` | Yes, with `.env` | Yes, with `.env` | Yes | Only while the wallet is unlocked, from memory |

## Keys and secrets

| Secret | Where it lives | How it is protected |
|---|---|---|
| **Seed phrase** (spending key) | Only in the `zeld-wallet` container, file `seed.age` | Encrypted with the wallet password in the [age](https://age-encryption.org) format (scrypt). The file has mode `0600` and is written atomically. Decrypted only into memory on unlock, held in `secrecy` types and dropped on lock. The key never leaves the wallet: the API asks the wallet to send and never gets the key. |
| **Wallet password** | Nowhere | Typed by the accountant after every restart. The API passes it to the wallet and never stores, caches or logs it. Validation errors never echo it. |
| **Login password** | Database, hashed | argon2id. Separate from the wallet password, so a stolen login does not unlock funds. |
| **Field encryption keys** | `.env` (`FIELD_ENCRYPTION_KEYS`) | Mode `0600`, generated on install, never in the database. Several keys allow rotation. |
| **JWT secret, wallet token, database password** | `.env` | Random, generated on install. The wallet accepts only requests with the token, compared in constant time. |
| **Certificate signing key** | Database | Ed25519 private key, stored encrypted with the field keys. Old keys can be retired. |
| **Backups** | A file you choose | One archive with the database, the wallet files and `.env`, encrypted with age (scrypt) by a password you set. |

## Cryptography

Zeld has **no cryptography of its own**: only proven libraries and standard schemes.

| Purpose | Algorithm | Library |
|---|---|---|
| Zcash keys, notes, transactions, fees | Orchard and Sapling, ZIP 32 keys, ZIP 317 fees | librustzcash (`zcash_client_backend`, `zcash_client_sqlite`, `zcash_keys`, `orchard`), pinned to one commit |
| Seed phrase on disk, backups | age with scrypt, ChaCha20-Poly1305 | `age` (Rust), `filippo.io/age` (Go) |
| Login passwords, address codes | argon2id, RFC 9106 defaults | `argon2-cffi` |
| Database fields | Fernet: AES-128-CBC and HMAC-SHA256, through MultiFernet for rotation | `cryptography` |
| Income certificates | Ed25519 over canonical JSON | `cryptography` |
| Sessions | JWT HS256 with a 256-bit secret, the algorithm is fixed when checking | `PyJWT` |
| Invite, refresh and setup tokens | 256-bit random tokens, stored as SHA-256 hashes | Python `secrets`, `hashlib` |
| Payslip proof in the memo | SHA-256 of the canonical payslip JSON | `hashlib` |
| Randomness | The operating system's generator | Python `secrets`, Go `crypto/rand`, Rust `SysRng` |

### How a payslip is proven

The payslip of a payout is written as canonical JSON (sorted keys, no spaces), and its SHA-256 goes into the memo of the transaction: `zeld:payslip:v1:<payslip_id>:<sha256>`. The memo is encrypted on chain, so only the company, the employee, and anyone the employee gives the certificate or a viewing key to can read it. Anyone holding the payslip file can recompute the hash and compare.

## Network

What a running installation connects to, and what it sends:

| Host | Why | What it learns |
|---|---|---|
| `testnet.zec.rocks:443` (lightwalletd) | Scanning the chain, sending transactions | The server's IP. Transactions are already encrypted. |
| `api.coingecko.com` | The ZEC price in USD and KZT | That someone asks for the price |
| `light.zcash.me/zns-testnet` (ZNS indexer) | Names of employees | Only that the list of names is downloaded, not which names |
| Let's Encrypt | The HTTPS certificate on a domain install | The domain |
| The server's own public address | Once in the setup wizard, to check that employees can open it | Nothing new, it is the same server |
| `ghcr.io`, `github.com` | Install and update only | The version being downloaded |

Inside the server, the wallet has no published port: only the API reaches it, inside the Docker network. The API and wallet containers do not run as root.

## Testnet only

Mainnet is blocked at three levels, so it cannot be enabled by a setting:

1. **Wallet type:** the wallet database is fixed to `TestNetwork` at compile time ([`apps/wallet/src/chain_db.rs`](apps/wallet/src/chain_db.rs)).
2. **Server check:** the wallet refuses a lightwalletd server whose chain is not `test` ([`apps/wallet/src/network.rs`](apps/wallet/src/network.rs)).
3. **API:** `zcash_network` accepts only `testnet` ([`apps/api/src/config/settings.py`](apps/api/src/config/settings.py)), and addresses of another network are rejected.

## Logs

Logs never contain passwords, seed phrases, amounts, addresses, memos or viewing keys. The journal of actions refuses such fields by code. The one secret printed on purpose is the one-time setup code on the first start, because the wizard cannot be opened without it. It is deleted once the company is created. The 6-digit address code is written to the log only outside production, for development.

## Known limits

- **The librustzcash wallet database (`wallet.db`) is not encrypted.** Anyone who reads the server's disk sees the payment history and the viewing key, but cannot spend.
- **A viewing key shows the whole history and cannot be revoked.** Employees should give a bank a certificate, not a viewing key.
- **No two-factor sign-in** for the accountant.
- **No limit on wallet unlock attempts.** scrypt makes each guess slow, but a stolen accountant session can keep trying.
- **No Content-Security-Policy and no HSTS** yet. Other browser headers are set: `nosniff`, `X-Frame-Options: DENY`, `Referrer-Policy: no-referrer`, `Permissions-Policy`.
- **Swagger UI is open** at `/api/docs`. The code is open source anyway.
- **IP installs use a self-signed certificate.** The browser warns until you trust it, see `zeld certificate`.
- **Encrypted fields show their length**, so a ciphertext hints at the size of a number.
- **Dependencies:** `npm audit` reports no known vulnerabilities in the web app. The Python and Rust dependencies have not been audited with `pip-audit` or `cargo audit` yet.
- **No external security review.** This is a hackathon project. Do not use it with real money.

## Future work

- **FROST:** split the spending key between the accountant and a director, so one person or one compromised server cannot spend alone.
- Encrypt `wallet.db`, add two-factor sign-in, limit unlock attempts, add CSP and HSTS.
- A command that re-encrypts every field when a key is rotated.
- A public registry of company signing keys, so any bank can verify a certificate offline.
- An external security audit before mainnet.
