# Project Name

## 1. Team
- Name:
- Role:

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

Starts the API and PostgreSQL together. The easiest way to try the project.

```bash
make up      # build and start
make logs    # follow the logs, the setup code is printed here
make down    # stop, the data is kept
```

### Option 2: locally

Runs the API on your machine and restarts it after every code change. Choose a database:

```bash
make api-dev DB=docker    # PostgreSQL is started in Docker
make api-dev              # your own PostgreSQL
```

For your own PostgreSQL, first create an empty database named `zeld` and check `DATABASE_URL` in `.env`
(run `make env` if the file does not exist yet). Tables are created automatically. Press `Ctrl+C` to stop.

### First start

1. Open Swagger at http://localhost:8000/api/docs. `GET /api/health` must return `"status": "ok"`.
2. Find `One-time setup code` in the console or in `make logs`.
3. Send the code to `POST /api/setup/company` to create the company and the accountant.
4. Copy `access_token` from the answer, click **Authorize** and paste it. Then follow the other setup steps.

Lost the code? Run `make setup-code`, or `make setup-code DB=docker` when the database is in Docker.

### Good to know

- Both options use port 8000, so run one at a time or change `API_PORT` in `.env`.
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

## 6. Testing

```bash
make test              # your own PostgreSQL
make test DB=docker    # PostgreSQL in Docker
make lint              # code style
make wallet-test       # wallet, unit tests
make wallet-lint       # wallet, code style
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