# Zeld

Self-hosted private accounting system based on Zcash

## 1. Team
- Name: Diana Zhakupbekova
- Role: Frontend Developer
---
- Name: Aiym Raiymbekova
- Role: Frontend Developer
---
- Name: Dias Ospan
- Role: Backend Developer
---
- Name: Trofim Bystritskiy
- Role: Backend Developer

## 2. Project Description
- What problem does your project solve? 
  - Cryptocurrency-based salaries are inconvenient and lack privacy. Other blockchains disclose salaries to everyone: colleagues, employees, and random people. Also, before Zeld, there was no way to conveniently submit salary reports to the bank using cryptocurrency. Zeld **solves** these **problems**
- Who is it for?
  - Small companies and remote development teams receiving salaries in cryptocurrency.
- How does it work?
  - The company prepares its own server and downloads the `zeld` command-line utility to it. Running `zeld install` deploys the whole system on that server automatically. Employees reach it through a domain, the office network or any VPN, such as ZeroTier. The company's accountant goes through the first setup, and the system gets its own ZEC wallet from which salaries are paid. The accountant sends employees invite links; they register, connect their wallets, and then receive payouts and see their payslips and income certificates.

## 3. Zcash Integration
- How does your project use or contribute to Zcash?
  - Each payout is a separate shielded transaction to the Orchard recipient's Unified Address. After NU6.3, the payment goes to the Ironwood pool. The payslip memo has the hash (`zeld:payslip:v1:<id>:<sha256>`). Replenishment is via the link ZIP-321.
  - **Address check through the memo.** Zeld accepts an employee's address only if it is a Unified Address with an Orchard receiver. It then sends 1000 zatoshi to that address with a random 6-digit code in the memo. The employee reads the code in their own wallet and enters it in Zeld. This proves the employee controls the address before any salary goes there. The code expires, and the number of attempts is limited.
  - **Zcash Names (ZNS).** An employee can link a name, for example `alice.zcash`, instead of typing a long address. Zeld resolves the name through the ZNS indexer and checks the address with the same memo code. Zeld keeps watching the name: if it starts to point to another address, the employee's unsent payouts pause until the new address is checked. A period that was already approved still pays to the address checked at approval, so changing a name can never redirect money already approved. To look names up, Zeld downloads the list of names and searches it locally, so the indexer does not learn which names the company looks for.
  - **Income certificate.** An employee can get a certificate of income signed by the company with Ed25519. A bank checks it without signing in and without a viewing key on the `/verify` page of the company server: the hash, the signature, that the key belongs to the company, that the certificate has not expired, and that the payslip hash matches the memo of the payment on the chain. Offline the bank can check the hash and the signature with the company's public key. Changing a single digit makes the certificate invalid.
- Which Zcash tools, libraries or protocols does it use?
  - librustzcash(`zcash_client_backend`, `zcash_client_sqlite`, `zcash_keys`, `orchard`, `zip321`). lightwalletd(`testnet.zec.rocks`), ZNS via indexer. Standards: Unified Addresses (ZIP 316), fees (ZIP 317), memo format (ZIP 302), payment request links for top-ups (ZIP 321).
- What information remains private, if applicable?
  - Amounts, recipients, and memos are hidden in the blockchain. In the database, amounts, addresses, and names are encrypted.
- Who can access this information, if applicable?
  - It depends on who's viewing it. An employee only sees their own payments, while an accountant sees the entire company. The bank sees what the employee discloses (a certificate or viewing_key), while an outside observer sees nothing.

## 4. Installation

There are three ways to run Zeld. Pick one:

| Way | For whom | What you get |
|---|---|---|
| **Production**: the `zeld` command-line utility | For those, who want the real zeld experience | The real wallet on Zcash testnet, HTTPS, nothing to build |
| **Docker**: `make up` | A quick look at the app, also on Windows | Everything in Docker on your machine, the real wallet on Zcash testnet, or a mock wallet that needs no coins |
| **Dev**: local run | Developers | The API and the web app on your machine, reload on every change |

### Production: the `zeld` command-line utility

You need a Linux or macOS machine with Docker and Docker Compose. Nothing else: it downloads ready images from the release.

Download `zeld` for your system from [the latest release](https://github.com/moera-sudo/zeld/releases/latest). There are builds for `linux-amd64`, `linux-arm64`, `darwin-amd64` and `darwin-arm64`. For example, on Linux x86-64:

```bash
curl -fLo zeld https://github.com/moera-sudo/zeld/releases/latest/download/zeld-linux-amd64
chmod +x zeld
sudo mv zeld /usr/local/bin/
```

Then install Zeld:

```bash
sudo zeld install --domain pay.example.com   # a server with a domain: free Let's Encrypt certificate
sudo zeld install --ip 192.168.1.10          # no domain: by IP address, e.g. office network or ZeroTier VPN
```

Without flags `zeld install` asks the questions itself. It creates the folder `/opt/zeld` (or `~/zeld` without `sudo`), generates every secret, starts all services and prints the address to open and a one-time setup code.

There is no Windows build of `zeld`. On Windows use the Docker way, see [Windows](#windows): it runs the same real wallet on Zcash testnet.

### Docker: `make up`

You need Docker with Compose and `make`. On Windows see [Windows](#windows) below. Demo data (`make demo`) also needs [uv](https://docs.astral.sh/uv/).

```bash
git clone https://github.com/moera-sudo/zeld.git
cd zeld
make up
```

`make up` creates `.env` with generated secrets, builds the images and starts the web app, the API, PostgreSQL and the real wallet on Zcash testnet. The first build of the wallet compiles the Zcash libraries and takes 10 to 20 minutes, later starts are fast.

### Windows

There is no `make` on Windows and no Windows build of `zeld`, so Zeld runs in Docker through WSL 2, the Linux that is built into Windows. The commands below need no `make`.

1. Open PowerShell as administrator, run `wsl --install`, restart the computer. Open **Ubuntu** from the Start menu and create a user.
2. Install [Docker Desktop](https://www.docker.com/products/docker-desktop/) and start it. In Settings, Resources, WSL integration check that Ubuntu is turned on.
3. In the Ubuntu terminal:

```bash
git clone https://github.com/moera-sudo/zeld.git ~/zeld
cd ~/zeld
sh scripts/init-env.sh                 # creates .env with generated secrets, real wallet by default
docker compose up -d --build --wait    # first build takes 10 to 20 minutes
docker compose logs api | grep "setup code"
```

4. Open http://localhost:3000 in your usual Windows browser, enter the setup code and continue with [Running: Docker](#docker).

Clone into the Ubuntu home folder as above, not into `C:\` (`/mnt/c`): there Git may change line endings and the scripts stop working.

The same commands without `make`:

| With `make` | Without `make` |
|---|---|
| `make up` | `sh scripts/init-env.sh && docker compose up -d --build --wait` |
| `make logs` | `docker compose logs -f` |
| `make down` | `docker compose down` |
| `make down up` | `docker compose down && docker compose up -d --build --wait` |
| `make setup-code` (Docker) | `docker compose exec api python -m src.cli setup-code` |

### Dev: local run

You need `make`, [uv](https://docs.astral.sh/uv/) (it installs Python itself), [Node.js](https://nodejs.org/) 22+ and Docker for PostgreSQL. You can use your own PostgreSQL instead of Docker. For the real wallet you also need [Rust](https://rustup.rs/), for the command-line utility [Go](https://go.dev/) 1.27+.

```bash
git clone https://github.com/moera-sudo/zeld.git
cd zeld
make env                  # creates .env and generates the secrets
cd apps/web && npm ci && cd ../..
```

No setting has to be changed by hand. Never commit `.env`: it holds the secrets.

## 5. Running the Project

### Production

1. Open the address printed by `zeld install`. On an IP install the browser warns about the certificate: accept it, or install it on office computers with `zeld certificate`.
2. Enter the setup code. A lost code is printed again by `zeld setup-code`.
3. Go through the setup wizard: the company, the accountant's login, then a new wallet (write the seed phrase down) or an import of an existing one.
4. Top up the company wallet with testnet coins (TAZ) from a faucet, e.g. [Valar faucet](https://faucet.testnet.valargroup.dev/). Money from outside can be spent after 10 confirmations, about 4 minutes (`WALLET_UNTRUSTED_CONFIRMATIONS`).
5. Add employees and send them invite links. Each employee needs a testnet wallet with a Unified Address, e.g. Zingo or Zkool in testnet mode.

Everyday commands:

| Command | What it does |
|---|---|
| `zeld status` | Shows whether every service and the wallet work |
| `zeld logs [api\|wallet\|db]` | Follows the logs |
| `zeld stop`, `zeld start` | Stops and starts Zeld, the data is kept |
| `zeld update` | Makes a backup, then installs the latest release |
| `zeld backup`, `zeld restore FILE` | Encrypted backup of all data, and restore from it |
| `zeld reset-password` | New login password for the accountant |

After editing `.env` run `zeld stop && zeld start`: `zeld restart` keeps the old settings.

### Docker

Open http://localhost:3000. The setup code is in the logs:

```bash
make logs    # look for "One-time setup code"
make down    # stop, the data is kept
```

To skip the wizard and get a ready company with employees and paid months, run `make demo` on a fresh installation instead (logins are in [Testing](#6-testing)).

The wallet is real and works on Zcash testnet. Go through the wizard and top up the wallet as in steps 3 and 4 of [Production](#production). The wallet first syncs with the chain, `make logs` shows its progress.

To try Zeld without coins, switch to the mock wallet that imitates the chain. Set these two lines in `.env` and restart:

```bash
WALLET_BACKEND=mock
COMPOSE_PROFILES=
```

```bash
make down up
```

The real wallet keeps its data in a Docker volume, so switching back to `WALLET_BACKEND=http` and `COMPOSE_PROFILES=wallet` finds it again.

### Dev

Run each command in its own terminal:

```bash
make api-dev DB=docker    # API on http://localhost:8000, PostgreSQL in Docker, Swagger at /api/docs
make web-dev              # web app on http://localhost:5173
make setup-code DB=docker # the one-time code for the setup wizard
```

With your own PostgreSQL drop `DB=docker`: the API uses `DATABASE_URL` from `.env`. The real wallet runs with `make wallet-dev` in another terminal and needs Rust. Without Rust set `WALLET_BACKEND=mock` in `.env`. `make help` lists every command.

## 6. Testing

### Automated tests

They run on Docker's PostgreSQL in separate test databases, your data is not touched.

| Command | What it checks | Expected result |
|---|---|---|
| `make test DB=docker` | API: payroll, priority queue, partial payouts, double sending, address check, access to other people's data, cancellation and dismissal | `319 passed` |
| `make bruno DB=docker` | Every API endpoint through the Bruno collection in `apps/zeld-bruno` | `172 Passed` requests, `358/358` assertions |
| `make wallet-test` | Rust wallet: seed encryption, payment idempotency, crash between steps | All tests pass |
| `make cli-test` | Go utility: install, `.env`, backups, updates | `ok` |
| `make lint web-lint wallet-lint cli-lint` | Code style of every part | No errors |

### Quick check on the mock wallet

Demo data works only on the mock wallet. Set `WALLET_BACKEND=mock` and `COMPOSE_PROFILES=` in `.env` (see [Docker](#docker)), then:

```bash
make up
make demo
```

Open http://localhost:3000 and sign in:

| Who | Login | Password |
|---|---|---|
| Accountant | `accountant` | `demo-accountant-password`, wallet password `demo-wallet-password` |
| Employee | `aigerim` | `demo-employee-password` |

What you should see:

1. **Payroll**: October is paid, November is a draft. Approve November with the password and press **Send payouts**: the payouts become Sent, then Confirmed.
2. **Payouts**: statuses and transaction ids. To see a payout wait, lock the wallet on the Wallet page before pressing **Send payouts**: the payouts wait and their icon explains why. Unlocking continues them.
3. **Journal**: **Export to Excel** downloads the journal. The audit package of October holds `payroll.xlsx`, payslips and `SHA256SUMS`.
4. **As `aigerim`**: only her own payouts, a payslip check against the chain, an income certificate as a JSON file.
5. **Without signing in, `/verify`**: upload the certificate and it is valid. Change one digit in the file and it is reported as forged.

`make demo` needs an installation where the wizard was not finished yet. `make demo-reset` deletes the database and the mock wallet so you can run it again, the real wallet volume is kept.

### End to end on Zcash testnet

Install with the `zeld` command-line utility, finish the wizard and top up the wallet (see [Running](#5-running-the-project)). Then one script walks through the whole payroll on the real chain:

```bash
make demo-testnet ZELD_URL=https://192.168.1.10 INSECURE=1   # INSECURE=1 accepts the self-signed certificate of an IP install
```

It asks for the accountant's login and for each employee's name and Unified Address, hires them, asks for the 6-digit code that arrives in the memo of the test transfer, pays a salary and a bonus. Expected result: the payouts reach Confirmed, the script prints their transaction ids, and the employee's wallet shows the payment with the payslip hash in the memo.


## 7. Project Limitations
For now, Zeld runs on Zcash Testnet only. Mainnet is switched off for two reasons:
1) The project requires a professional security review
2) Mainnet testing requires fees

### Incomplete features:
| Feature | State |
|---|---|
| **Several teams on one server** | One installation serves one company. The data model is ready for more: every record has `company_id`, membership has a role, the wallet has `account_id`. The missing parts are creating more teams, a team switcher in the interface and backups per team. |
| **Certificate verification for any bank** | A bank checks an income certificate on the `/verify` page of the company's own server. That works only if the server is on a public domain, and an installation reached by IP inside an office network is out of reach. Offline, the bank can check the hash and the Ed25519 signature, but nothing proves the key belongs to the company. The plan is a central Zeld registry of public company keys and revocations, which never sees salaries, addresses, names, memos or viewing keys. Until then, the company publishes its key fingerprint, for example on its website. |
| **Public employee cabinet** | Employees reach Zeld only where the server is reachable: on the office network, over a VPN such as ZeroTier, or on a public domain. Reaching it from anywhere needs an end-to-end encrypted relay, where the relay sees only ciphertext. It is not built. |
| **Two-person approval (FROST)** | Large payouts should need both the accountant and a director, with the spending key split by threshold signatures. This waits until FROST is stable in librustzcash and supported by wallets. |
| **Two-factor sign-in** | The accountant signs in with a password only. Sensitive actions ask for the password again. |
| **Self-update of the command-line utility** | `zeld update` updates the server, not the `zeld` command-line utility itself. A new version of it is downloaded from Releases by hand. |
| **Tax report** | `GET /api/reports/taxes` applies one flat rate (`REPORTS_TAX_RATE_PERCENT`). It is an estimate, not a tax calculation for a real jurisdiction. |

### Known issues:
- `zeld restart` does not apply changes to .env. It restarts the containers with their old settings. Use `zeld stop && zeld start` instead.
- Importing an old wallet without a birthday height is slow: setting a birthday height would help
- Self signed certificate on IP installations. With `zeld install --ip`, the browser warns on the first visit until you trust certificate. `zeld certificate` exports the root certificate for that.
- The wallet db is not encrypted. The seed is encrypted with the wallet password, but `wallet.db` of librustzcash is not. Anyone who reads the server's disk can see the payment history and the viewing key, but cannot spend funds.
- The wallet must be unlocked after every restart. The wallet password is never stored, so until the accountant unlocks it, payouts wait and their status explains why
- Payouts need confirmed funds. A payout waits until the change from earlier payouts confirms. 
- Payslip format v1 has no separate random salt. The random `employee_id`, which is not in the memo, plays that role.

### Review and AI-Generated code
Nobody in Zeld team is a professional cybersecurity specialist. Therefore, for the use of `zeld` in real companies, an initial code review by cryptography and security experts is strictly required, in particular approval from the Zcash developers.

Most of the code was generated by a single model, Claude Opus 5.5. However, all coding patterns, testing, approaches to security, dependencies, architecture, and so on, were mostly planned and approved by developers from the Zeld team.

As mentioned earlier, the Zeld development team consists of enthusiastic students, and therefore it is important to mention in Project Limitations the need for extensive code review by security experts.

## What was done before the weekends
Most of the project was completed before the official start of the hackathon (in accordance with the rules) on Saturday morning. Over the weekend, we worked remotely on testing, tweaking, and security checks, as well as creating documentation and a demo. During the rest of the week, we actively developed the project.
All rules (licenses) for using third-party code (in our case, libraries and Zcash developer tools) were observed.

## 8. Demo
- Link to your video presentation: https://t.me/zcashkz/595/1911

For more information about the project, please see [OVERVIEW.md](OVERVIEW.md) 

For more information about security and cryptography, please see [SECURITY.md](SECURITY.md).