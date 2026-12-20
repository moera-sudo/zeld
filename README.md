# Zeld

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
- Who is it for?
- How does it work?

## 3. Zcash Integration
- How does your project use or contribute to Zcash?
- Which Zcash tools, libraries or protocols does it use?
- What information remains private, if applicable?
- Who can access this information, if applicable?

## 4. Installation

Clone the repository and run every command from its root.

| Way to run | What you need |
|---|---|
| In Docker | Docker with Compose, `make` |
| Locally | [uv](https://docs.astral.sh/uv/), `make`, PostgreSQL (your own or from Docker) |

Nothing has to be configured by hand: the first command creates `.env` and generates the secrets.

## 5. Running the Project

### Option 1: in Docker

Builds and starts the web app, the API and PostgreSQL together. The easiest way to try the project.

```bash
make up      # build and start, then open http://localhost:3000
make logs    # follow the logs, the setup code is printed here
make down    # stop, the data is kept
```

### Option 2: locally

Runs the API on your machine and restarts it after every code change. Choose a database:

```bash
make api-dev DB=docker    # PostgreSQL is started in Docker
make api-dev              # your own PostgreSQL
```

In a second terminal start the web app at http://localhost:5173, it needs [Node.js](https://nodejs.org/) 22+
and `npm ci` in `apps/web` once:

```bash
make web-dev
```

For your own PostgreSQL, first create an empty database named `zeld` and check `DATABASE_URL` in `.env`
(run `make env` if the file does not exist yet). Tables are created automatically. Press `Ctrl+C` to stop.

### First start

1. Open the web app: http://localhost:3000 in Docker, http://localhost:5173 locally. It opens the setup wizard.
2. Find `One-time setup code` in the console or in `make logs`.
3. Enter the code and follow the wizard: the company, the accountant and the wallet.

The API alone is available in Swagger at http://localhost:8000/api/docs.

Lost the code? Run `make setup-code`, or `make setup-code DB=docker` when the database is in Docker.

### Good to know

- Both options use port 8000, so run one at a time or change `API_PORT` in `.env`. The Docker web app uses `WEB_PORT`.
- The local and the Docker database are separate, each one needs its own setup.
- All settings are described in `.env.example`.
- By default the wallet is simulated (`WALLET_BACKEND=mock`), no real transactions are sent.

### Real wallet on testnet

1. In `.env` set `WALLET_BACKEND=http` and `COMPOSE_PROFILES=wallet`.
2. Run `make up`. The first build of the wallet takes several minutes. Without Docker run `make wallet-dev` in one
   terminal and `make api-dev` in another, this needs Rust, `cmake` and `clang`.
3. Use an installation without a company: a wallet created by the mock does not exist in the real one.
4. Top up the address from `GET /api/account/address` with test coins, e.g. from https://fauzec.com.

After every restart the wallet is locked until the accountant enters the wallet password. The volume `wallet-data`
(locally `apps/wallet/data`) holds the encrypted seed and the record of payments. Never delete it while it has money.

### On a company server: the `zeld` CLI

A server needs only Docker with Compose. Download `zeld` for your platform from GitHub Releases and run:

```bash
chmod +x zeld-linux-amd64 && sudo mv zeld-linux-amd64 /usr/local/bin/zeld
sudo zeld install        # 2-3 questions, then prints the address and the setup code
zeld status              # services, wallet, setup progress, disk space
zeld logs [api|wallet|db]
zeld start | stop | restart
zeld setup-code          # a new one-time code for the setup wizard
zeld reset-password      # a new login password for the accountant
zeld backup              # encrypted backup into the backups folder, the wallet keeps running
zeld restore FILE        # bring Zeld back from a backup, on the same or a new server
zeld update              # backup, then the latest version with its migrations
```

A backup is one file encrypted with a password by [age](https://age-encryption.org): the database, the wallet files
(encrypted seed and the record of payments) and `.env` with the keys. It can be opened with the standard `age` tool
too. For scheduled backups use `zeld backup --password-file FILE --keep 7`. Copy backups off the server. A restored
backup does not know payouts made after it, check the wallet history before paying anyone again.

`zeld install` asks how employees open Zeld (by IP inside the office network or by a domain with HTTPS), generates
all secrets into `.env` and starts the release images. Company, accountant and wallet are configured afterwards in
the setup wizard in the browser. Back up `.env`: without `FIELD_ENCRYPTION_KEYS` the encrypted data cannot be read.

Every command finds the installation by itself (`--dir`, `ZELD_DIR`, the current folder, `/opt/zeld`, `~/zeld`).
The variables the deploy compose file must use are described in [docs/deployment.md](docs/deployment.md).

### Releasing a version

```bash
git tag v0.1.0 && git push origin v0.1.0
```

GitHub Actions (`.github/workflows/release.yml`) builds the `api` and `wallet` images into `ghcr.io`, then creates a
release with the `zeld` binaries, `SHA256SUMS` and `deploy/docker-compose.yml`. After the first release make the
packages public once: Packages → `zeld-api` and `zeld-wallet` → Package settings → Change visibility. `make
cli-release version=v0.1.0` builds the same files locally into `cli/dist`.

## 6. Testing

```bash
make test              # your own PostgreSQL
make test DB=docker    # PostgreSQL in Docker
make lint              # code style
make wallet-test       # wallet, unit tests
make wallet-lint       # wallet, code style
make cli-test          # CLI, needs Go
make cli-lint          # CLI, code style
make test-testnet account=<uuid>   # real payments through the running, unlocked and funded wallet
```

Tests use a separate `zeld_test` database, which is created automatically. All tests must pass.

API requests for [Bruno](https://www.usebruno.com) are in `apps/zeld-bruno`. `make bruno` runs all of them against a
fresh API in a separate `zeld_bruno` database, it needs Node.js and downloads the Bruno CLI on the first run.

To send them by hand, open the folder in Bruno, choose the `local` environment and go through the folders from top to
bottom. The `setup` folder works once and needs `setupCode` from `make setup-code`. If Zeld is already set up, skip
it and write your own login and passwords to the environment, but do not commit them.

## 7. Project Limitations
- Incomplete features:
- Known issues:

## 8. Demo
- Link to your video presentation:
- Link to your application (if available):