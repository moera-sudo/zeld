This file describes the core development rules for the Zeld project. Claude Code must follow all standards described here during development

# Project Zeld
Zeld is a self-hosted application for private salary payouts in Zcash. A company deploys Zeld on its own server. The accountant creates a team and a shared company account, invites employees via a one-time link (5-minute TTL), configures the payroll (fiat salary converted to ZEC, priorities, payout windows), approves the period — and payouts are sent automatically as shielded transactions (to the Orchard receiver of a Unified Address, settled in the Ironwood pool since NU6.3) with the payslip hash in the memo. Each employee sees only their own payouts. An employee can get a signed income statement, which a bank verifies via a viewing key.

## Stack
Backend API : Python [FastAPI], uv — `apps/api`
Wallet service : Rust [axum, librustzcash: zcash_client_backend, zcash_client_sqlite] — `apps/wallet` (crate `zeld-wallet`)
CLI : Go — `cli` (binary `zeld`: install, status, update, backup/restore, logs)
Frontend : React, TypeScript, Vite, Tailwind — `apps/web`
Database : PostgreSQL, SQLAlchemy 2.0, Alembic
Infra : Docker, docker-compose
Zcash : testnet (TAZ), lightwalletd `testnet.zec.rocks:443`, ZNS (Zcash Names) via the indexer HTTP API

## Repository Structure
zeld
├── CLAUDE.md
├── README.md
├── LICENSE - AGPL-3.0
├── SECURITY.md - trust model, who sees what, residual risks
├── Makefile - Mandatory to use, all key project commands go into Make
├── docker-compose.yml - dev and running for judges
├── .env.example - no secrets
├── apps
│   ├── api - FastAPI
│   ├── wallet - Rust zeld-wallet
│   └── web - React
├── cli - Go zeld
├── deploy - Dockerfiles, prod-compose, Caddy/HTTPS
├── docs - architecture, docs/adr, diagram
└── scripts - test data seeding, demo scenario

## Backend Structure
### Service Structure
apps/api
├── Dockerfile
├── pyproject.toml
├── uv.lock
├── migrations - Alembic, files are named 0000_initial.py, 0001_name.py
├── tests
└── src
    ├── config - settings.py, database.py (engine, get_db, base models), logging.py
    ├── utils - Shared helpers: encryption, security (passwords, tokens), redaction
    ├── wallet - WalletClient (HTTP client for zeld-wallet) + mock for development and tests
    ├── features
    ├── dependencies.py - Global application dependencies, e.g. get_auth, require_accountant, get_wallet
    ├── exceptions.py - Base domain errors and exception handlers
    ├── main.py - FastAPI application entry point
    ├── models.py - Aggregates models from all features
    └── router.py - Aggregates routes under the common /api/ endpoint

### Features
setup (first-run setup wizard), auth, account (company balance, top-up address, wallet unlock), team, invites, rates, payroll, payouts, scheduler, employee, journal, documents (income statements, Ed25519), verify (verification page), zns, reports

### Feature Structure
Recommended architecture for each feature. All functions, exceptions, configs and constants must be local to the feature
├── router.py
├── schemas.py  # pydantic models
├── models.py  # db models
├── dependencies.py  # only functions for Depends
├── config.py  # settings class, values from .env or defaults
├── constants.py  # only enums and protocol constants
├── exceptions.py
├── service.py
└── utils.py

## Architecture
Modular monolith, not microservices. Components: web → api → wallet (Rust) → lightwalletd → Zcash network. api and wallet communicate over local HTTP inside the docker network; wallet is not exposed externally. All third-party services (PostgreSQL, wallet) start in docker-compose.yml together with the backend. The `zeld` CLI manages docker-compose on the client's server.
api works with the wallet only through the WalletClient interface. Until zeld-wallet is ready, a mock with the same interface is used.

## Security Rules
This is a privacy product; the rules below are mandatory
- During development — TestNet only. Do not enable Mainnet without my permission
- The spending key is stored only in zeld-wallet, encrypted, and is decrypted with the accountant's password at startup. The spending key never leaves zeld-wallet. The wallet password and seed phrase only pass through api in transit (create, import, unlock): api never stores, caches or logs them. The login password is separate from the wallet password, and api stores only its argon2 hash
- Sensitive fields (salaries, amounts, addresses, full names) are encrypted at the application level before being written to the DB
- An employee has access only to their own data. Every endpoint checks the role and the resource owner; this is covered by tests
- Payouts are idempotent: a unique payout key (`salary:{employee_id}:{period_id}` or `bonus:{bonus_id}`) protects against double sending. A payout with an unknown outcome is never re-sent until the wallet proves the previous transaction expired
- An employee address is accepted only if shielded (Unified Address with an Orchard receiver) and only after a test transfer with a code in the memo. An address change in ZNS pauses payouts until re-verification
- Do not log amounts, addresses, memos and viewing keys in plaintext

## Coding Standarts
- Code must be easy to read and maintain: descriptive names, short functions, one line at the top of a file about its purpose
- Everything that can be configured (lifetimes, limits, timeouts) is a field with a default in a settings class, not a constant
- Endpoints take dependencies explicitly: `db: AsyncSession = Depends(get_db)`
- All complex or multi-step commands are written to the Makefile. Claude Code also uses commands from the Makefile instead of writing them directly
- Comment standard: do not use multi-line comments, especially ones framed by long lines. Comments are divided into: **Important, !Critically dangerous, TODO - do later, ? - comment with a question, and standard language comments for everything else
- Every endpoint and router is described in detail for Swagger using FastAPI features (summary, description, response_model, responses with error codes)
- All Swagger documentation, code comments and logs are in English
- Logging: high log coverage of all important processes where logging is actually needed, with correct use of levels (DEBUG, INFO, WARNING, ERROR, CRITICAL). Logs only in English and without sensitive data. Use DEBUG logging where it significantly simplifies testing, e.g. logging verification codes in DEBUG mode during development
- Error handling: domain exceptions in the feature's exceptions.py, clear HTTP responses, wallet and network errors do not crash the application
- High test coverage. Tests are mandatory for payroll, queue and priorities, partial payout, double sending, address verification and access control
- API endpoint coverage with Bruno tests. Bruno collection path: apps/zeld-bruno
- At the top of source files: `SPDX-License-Identifier: AGPL-3.0-or-later`

## Tips
Secondary recommendations that may be skipped if there are architectural reasons
- Use uvloop and httptools
- Use async for instead of while True
- Use HTTPX AsyncClient instead of TestClient
- Use Lifespan State instead of app.state
- Rust: cargo clippy and cargo fmt with no warnings. Go: go vet and gofmt

## What NOT to DO
- Do not add dependencies (uv, cargo, go, npm) without my permission
- Do not modify files outside your component unless required by the task
- Do not commit .env, wallet files, seed phrases, keys, API secrets or personal contacts
- Do not write custom cryptography — only proven libraries (librustzcash, PyNaCl, argon2, cryptography)
- Do not use experimental Zcash features (FROST, bound notes, memo stones) without approval
