# Zeld Overview

A tour of Zeld: what it can do, how payouts work, how the project is built, the `zeld` command-line utility, and every screen of the app.

What Zeld is, how it uses Zcash, and how to install, run and test it is in [README.md](README.md). The threat model, keys, cryptography and who sees what are in [SECURITY.md](SECURITY.md).

## Contents

1. [What Zeld can do](#what-zeld-can-do)
2. [Payouts](#payouts)
3. [Audit package](#audit-package)
4. [Architecture](#architecture)
5. [The `zeld` command-line utility](#the-zeld-command-line-utility)
6. [Screen tour](#screen-tour)
7. [Repository map](#repository-map)

## What Zeld can do

**For the accountant**

- First-run setup wizard: company, network check, wallet, payout schedule. It opens only with a one-time setup code printed on the server.
- Company wallet: create a new one (the seed phrase is shown once and must be confirmed) or import an existing one.
- Team: add employees, set salary and priority, pause, reset access, dismiss.
- One-time invite links that expire after 5 minutes. The employee sets their own login password.
- Payroll periods: create a draft, check the calculation with the live ZEC rate and fee estimate, approve.
- Salaries in USD or KZT, converted to ZEC at the moment of sending.
- Automatic payouts on the payout day, or right away with **Send payouts**.
- Bonuses: one-off payments outside the payroll.
- Cancelling a payout that has not been sent.
- Journal of every important action, with filters and export to Excel.
- Audit package for each period.
- Reports: a tax estimate for a year and a forecast of the company balance against upcoming payrolls.

**For the employee**

- Their own profile, payout address, payouts, payslips and certificates.
- Payout address confirmed with a code in the memo of a test transfer.
- Optional Zcash Name, for example `alice.zcash`.
- Signed income certificate, ready to hand to a bank.

**For the bank**

- A public `/verify` page on the company's server to check a certificate.

## Payouts

### When payouts go out

- **Automatically.** Approved salaries start on the company payout day (a day of the month, 1 to 28, the first one on or after the end of the period) at `PAYOUT_START_HOUR` (9:00 by default) in the company timezone.
- **Manually.** The **Send payouts** button on the Payroll page starts them right away.
- **Bonuses** go out when the accountant presses **Pay**, once no salaries are waiting.

### Priority queue

When the balance is short, payouts go in priority order and the rest wait for a top-up. A problem with one employee, for example an unconfirmed address, does not block the others. Each waiting payout has an icon that explains why it waits and what to do.

### One transaction per payout

Payouts are never batched. Some wallets show only the first recipient of a transaction with several outputs, and one transaction per payout keeps each payout's status and proof separate.

### Statuses

| Status in the app | Meaning |
|---|---|
| Waiting | Approved, not sent yet: waiting for the payout day, money, an unlocked wallet or a confirmed address |
| Sending | Zeld has handed the payout to the wallet |
| Checking | The outcome is unknown after a crash or a network error; Zeld asks the wallet what happened |
| Sent | The transaction is broadcast |
| Confirmed | The transaction is mined and has enough confirmations |
| Failed | The wallet refused it for a known reason, nothing was sent |
| Cancelled | The accountant cancelled it before sending |

### Each payout is sent at most once

Every payout has a unique key: `salary:{employee_id}:{period_id}` or `bonus:{bonus_id}`. Zeld saves the payout as `sending` before it calls the wallet, and the wallet records the key before it builds the transaction. If the server crashes or the network drops in the middle, the payout becomes Checking and is never sent again blindly: Zeld asks the wallet what happened and resends only after the wallet proves the earlier transaction expired. Retrying, double clicks and two workers at once all end in one transaction. This is covered by tests, including a crash between every step.

### Chain check

Zeld reads the memo of each sent transaction back through the wallet and compares the payslip hash in it with the payslip it stores. Results: `match`, `mismatch`, `not_a_payslip`, `transaction_unknown`, `not_sent`, `wallet_unavailable`. If someone edits the database after approval, the check shows `mismatch`.

## Audit package

One ZIP per period for an auditor or a tax office. The same period always gives the same archive.

| File | Contents |
|---|---|
| `payroll.xlsx` | One row per payout with rates, amounts, fees, chain check and payslip hash |
| `payslips/*.json` | The exact bytes that were hashed into the memo |
| `certificates/*.json` | Income certificates issued for these payouts |
| `signing_keys.json` | Public keys that sign the certificates |
| `period.json` | Dates, status and the frozen exchange rates |
| `README.txt` | What each file is and how to check it |
| `SHA256SUMS` | Checksums of every file: `sha256sum -c SHA256SUMS` |

## Architecture

Zeld is a modular monolith: a few containers that run together on one server with Docker Compose.

| Component | Technology | What it does |
|---|---|---|
| **caddy** | Caddy | The only public entry point, ports 80 and 443. HTTPS with Let's Encrypt for a domain, or with its own local certificate authority for an IP address. Sends `/api` to the api and everything else to web. |
| **web** | React, TypeScript, Vite, Tailwind, nginx | The accountant's and employee's app and the public `/verify` page. |
| **api** | Python, FastAPI, SQLAlchemy 2.0, Alembic | Business logic. Runs database migrations on start. Talks to the wallet only through the `WalletClient` interface, with a mock of the same interface for development and tests. |
| **db** | PostgreSQL | All app data, sensitive fields encrypted by the api. |
| **wallet** | Rust `zeld-wallet`: axum, `zcash_client_backend`, `zcash_client_sqlite` | Syncs with the chain through lightwalletd, builds and broadcasts transactions, keeps its own record of payout keys. No published port. |
| **`zeld`** | Go | Command-line utility that installs and runs all of the above on the server. |

Outside the server Zeld talks to lightwalletd (`testnet.zec.rocks:443`), CoinGecko for the ZEC rate and the ZNS indexer.

### Inside the api

Each feature lives in its own folder under `apps/api/src/features/` with its own router, schemas, models, service and exceptions.

| Feature | Purpose |
|---|---|
| `setup` | First-run wizard, one-time setup code |
| `auth` | Login, refresh tokens, password confirmation |
| `account` | Company balance, top-up address, wallet unlock and lock |
| `team` | Employees, statuses, payout addresses and the memo code check |
| `invites` | One-time invite and password reset links |
| `payroll` | Periods, salaries, payslips, calculation, approval |
| `payouts` | Payout core: prepare, execute, reconcile, cancel |
| `bonuses` | One-off payouts |
| `scheduler` | Payout day, retries, reconciliation, hourly ZNS refresh |
| `employee` | The employee's own cabinet |
| `journal` | Action log and Excel export |
| `documents` | Chain check, income certificates, audit package |
| `verify` | Public certificate check and public keys |
| `zns` | Zcash Names |
| `reports` | Tax estimate and balance forecast |

### Wallet service

The api calls `zeld-wallet` over HTTP inside the Docker network with `Authorization: Bearer <WALLET_TOKEN>`. Amounts are integers in zatoshi. Errors are `{"code", "message"}`, and each carries `outcome_unknown`: when it is true (a timeout), the money may have left and the api must ask `GET /v1/sends` instead of sending again.

| Endpoint | Purpose |
|---|---|
| `GET /v1/status` | Sync height, lock state |
| `POST /v1/wallet`, `/confirm-seed`, `/import` | Create a wallet, confirm the seed, import one |
| `POST /v1/wallet/unlock`, `/lock` | Unlock with the wallet password, lock |
| `GET /v1/accounts/{id}/address`, `/balance`, `/incoming` | Top-up address, spendable and pending balance, incoming transfers |
| `POST /v1/accounts/{id}/fee` | Fee estimate |
| `POST /v1/accounts/{id}/sends` | Send with an `idempotency_key` |
| `GET /v1/sends?idempotency_key=` | What happened to a send |
| `GET /v1/transactions/{txid}/memo` | Memo of a sent transaction, for the chain check |
| `POST /v1/addresses/validate` | Network and Orchard receiver check |

How `send` treats a key:

| Situation | Result |
|---|---|
| Same key, same data | The existing result, no new transaction |
| Same key, other data | `idempotency_conflict` |
| Refused before a transaction exists | Error, the key stays free |
| Earlier transaction `expired` | A new attempt. `expired` is reported only when the wallet is synced, the transaction is in no block and 10 blocks have passed after its expiry height |

The record of a send is saved before the transaction is built. After a crash the wallet looks for a transaction built for the interrupted send: if it exists, that same transaction is broadcast; if not, the key becomes free and the send can be repeated. The logic of `payment.rs` and `recovery.rs` does not depend on the Zcash library, so tests replay crashes, expiry and repeats on a simulated chain. `zeld backup` dumps the api database first and the wallet second, so a restored wallet knows every payout the database knows.

For development, `WALLET_BACKEND=mock` replaces the wallet with an in-memory chain of the same interface: it starts with 10 TAZ, makes a block every 5 seconds and can simulate top-ups and failures. It is refused in production.

### Inside the web app

The frontend in `apps/web` is split into feature folders that match the api: each one has its own pages, API calls and components. Features import each other only through their `index.ts`, and shared building blocks live in `shared/`.

## The `zeld` command-line utility

`zeld` is a single Go binary that turns a clean Linux server into a running Zeld. It downloads the release `docker-compose.yml`, writes `.env` with freshly generated secrets, pulls the images from `ghcr.io/moera-sudo`, starts everything, and later handles backups and updates.

The installation folder is `/opt/zeld` when run with `sudo` and `~/zeld` otherwise. Every command finds it automatically and also accepts `--dir DIR`.

![zeld help and zeld logs](screenshots/zeld-cli.png)

*`zeld help` lists the commands of v0.4.0. `zeld logs` follows all services: the wallet syncing to the latest testnet block, and the api creating a salary payout transaction.*

### Commands

| Command | What it does | Options |
|---|---|---|
| `zeld install` | Checks Docker, downloads the release compose file, generates `.env` with random secrets, starts all services and prints the address and the one-time setup code. Without flags it asks the questions itself. | `--domain` for HTTPS with Let's Encrypt, `--ip` when there is no domain (found automatically), `--port` (443), `--compose FILE`, `--yes` |
| `zeld status` | Shows which services are running and healthy. | |
| `zeld logs` | Shows and follows logs of all services or one of them. | `[api\|wallet\|db]`, `--tail N` (100), `--no-follow` |
| `zeld start` | Starts all services. | |
| `zeld stop` | Stops all services. Data is kept. | |
| `zeld restart` | Restarts the containers with their current settings. | |
| `zeld setup-code` | Prints a new one-time code for the setup wizard. | |
| `zeld certificate` | Saves the root certificate of Caddy's local authority, to install on office computers when Zeld runs on an IP address. | `--output FILE` |
| `zeld reset-password` | Sets a new login password for the accountant. | |
| `zeld backup` | Makes one encrypted archive of the database, the wallet files, `.env` and `docker-compose.yml`. | `--output FILE`, `--password-file FILE`, `--keep N` |
| `zeld autobackup` | Turns daily backups on or off with a systemd timer (a system timer as root, a user timer otherwise). Without systemd it prints a crontab line. | `on\|off\|status`, `--time HH:MM`, `--keep N`, `--output DIR`, `--password-file FILE` |
| `zeld restore` | Restores an installation from a backup archive. | `BACKUP_FILE`, `--password-file FILE`, `--yes` |
| `zeld update` | Makes a backup, then installs the latest release (or the one given). The api runs the database migrations on start. | `--version vX.Y.Z`, `--password-file FILE`, `--no-backup`, `--compose FILE`, `--yes` |
| `zeld version` | Prints the version. | |

### Backups on a schedule

```bash
sudo zeld autobackup on --time 03:00 --keep 14 --output /mnt/disk --password-file /root/zeld-backup.pass
zeld autobackup status
sudo zeld restore /mnt/disk/zeld-backup-2026-12-20-030000.tar.age --password-file /root/zeld-backup.pass
```

`--password-file` lets a timer make backups without asking for the password. `--keep` deletes older archives in the same folder.

## Screen tour

### Accountant

#### Sign in

![Sign in](screenshots/signin.png)

The login page. Before setup, a banner says the server is not set up yet and links to the setup wizard. Accountant and employees use the same page; the role decides which cabinet opens.

#### Setup wizard

![Setup wizard](screenshots/setup.png)

Five steps: Company, Network, Wallet, Payouts, Done. Step one asks for the one-time setup code from the server (`zeld setup-code`), the company name, the accountant's login and password, the salary currency (fixed after setup) and the company timezone. The next steps check the connection to lightwalletd, create or import the wallet and set the payout day.

#### Employees

![Employees](screenshots/employees.png)

The team list, filtered to the current team by default. Each row shows the employee's status and the actions **Edit**, **Salary**, **Reset access**, **Pause** and **Dismiss**. **Add employee** creates an employee and a one-time invite link. The header shows the wallet state ("Wallet active") and the company name.

#### Payroll

![Payroll](screenshots/payroll.png)

Create a new period by its first and last day, then review it. The cards show total salaries, the amount to send in ZEC, the network fee estimate and the total. The table lists every employee with their salary, the ZEC rate and the amount. This period is Paid, with 13 of 13 payouts confirmed. **Calculation** opens the detailed numbers, **Audit package** downloads the ZIP for an auditor.

#### Payouts

![Payouts](screenshots/payouts.png)

Every payout, salaries and bonuses, with filters by status and employee. Columns: time, employee, type, amount in TAZ, salary in fiat, status and the transaction ID. **Payslip** downloads the payslip whose hash is in the memo. A payout that has a problem shows a small icon; hovering over it explains what happened and what to do.

#### Journal

![Journal](screenshots/journal.png)

A log of important actions: periods paid, payouts sent and confirmed, certificates issued, audit packages downloaded, keys created. Filter by date range and employee, and **Export to Excel**.

#### Journal in Excel

![Journal export in a spreadsheet app](screenshots/zeldexceljournal.png)

The exported journal opened in a spreadsheet app. A title, a note with the timezone and the number of entries, a dark frozen header with filters, readable action names and details. Cells are plain text, so nothing in the file can run as a formula.

#### Payroll table in the audit package

![payroll.xlsx from the audit package](screenshots/payroolexceltable.png)

`payroll.xlsx` from the audit package: one row per employee with the status, salary, amount in ZEC, network fee, rate, rate time and source, the chain check ("Match"), the transaction ID and the payslip's SHA-256. Totals are at the bottom. An auditor can match each row to the payslip file and to the memo on chain.

### Employee

#### Profile

![Employee profile](screenshots/employeeprofile.png)

The employee's cabinet has four pages: Profile, Address, Payouts and Documents. The profile shows the full name, job title, company and login. Until the payout address is confirmed, the header shows a "Confirm address" warning.

#### Payout address

![Payout address and Zcash name](screenshots/employeeadress.png)

The current confirmed address and a field for a new one. **Send test transfer** sends a small amount with a 6-digit code in the memo; the employee reads it in their wallet and types it back. Changing the address pauses payouts until the new one is confirmed. Below, the employee can link a Zcash Name such as `alice.zcash`. The header shows "Payouts active".

#### My payouts

![Employee payouts](screenshots/employeepayouts.png)

Only this employee's payouts: amount in TAZ, salary in fiat, the ZEC price used, status and transaction ID.

#### Documents

![Payslips and income certificates](screenshots/employeedocuments.png)

Payslips for each period, with **Payslip** to download it and **Get certificate** to request a signed income certificate. Issued certificates show the date and validity (90 days by default) and can be downloaded again. The page tells the employee where the bank checks the file: the server's `/verify` address.

### Bank

#### Check a certificate

![Verify page](screenshots/verify.png)

A public page on the company's server, no login needed. The bank uploads the certificate file.

#### Result

![Verified certificate](screenshots/verified.png)

The result lists each check: a Zeld certificate, content not changed, signature correct, company key known, still valid. Below are the company, employee, period, salary, amount paid in TAZ and issue date, and a line confirming that the certificate matches the payment on the Zcash network.

## Repository map

| Path | Contents |
|---|---|
| `apps/api` | FastAPI backend, Alembic migrations, tests |
| `apps/wallet` | Rust `zeld-wallet` |
| `apps/web` | React frontend |
| `apps/zeld-bruno` | Bruno collection covering every API endpoint |
| `cli` | Go `zeld` command-line utility |
| `deploy` | Production `docker-compose.yml` used by releases |
| `scripts` | Demo data (`make demo`, `make demo-testnet`), env setup, Bruno runner |
| `screenshots` | The images on this page |
| `Makefile` | Every project command |
