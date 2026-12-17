# SPDX-License-Identifier: AGPL-3.0-or-later
.DEFAULT_GOAL := help
API := apps/api
WALLET := apps/wallet

include .env

# DB=local uses DATABASE_URL from .env, DB=docker uses the container from docker-compose.yml
DB ?= local
ifeq ($(DB),docker)
DB_URL = postgresql://postgres:$(POSTGRES_PASSWORD)@localhost:$(POSTGRES_PORT)/zeld
DB_READY = db
else ifeq ($(DB),local)
DB_URL = $(DATABASE_URL)
DB_READY = env
else
$(error DB must be local or docker)
endif

# The API reads everything else from .env by itself
API_ENV = DATABASE_URL="$(DB_URL)"
# 0000, 0001, ...: the number of existing migrations is the next free number
NEXT_MIGRATION = $(shell printf '%04d' $$(ls $(API)/migrations/versions/*.py | wc -l))

.PHONY: help env up down logs db api-dev migrate migration test bruno lint fmt \
	setup-code reset-accountant-password wallet-dev wallet-build wallet-test wallet-lint test-testnet

help: ## Show available commands
	@grep -hE '^[a-z-]+:.*##' $(MAKEFILE_LIST) | sed 's/:.*## /\t/' | expand -t 28

env: .env ## Create .env and generate missing secrets

# Runs on every call and changes .env only when something is missing, then Make re-reads it
.env: FORCE
	@./scripts/init-env.sh
FORCE:

up: env ## Build and start everything in Docker
	docker compose up -d --build --wait

down: ## Stop containers, data is kept
	docker compose down

logs: ## Follow container logs
	docker compose logs -f

db: env ## Start only PostgreSQL in Docker
	@docker compose up -d --wait db

api-dev: migrate ## Run the API locally with reload (DB=local|docker)
	@cd $(API) && $(API_ENV) uv run uvicorn src.main:app --reload --port $(API_PORT)

migrate: $(DB_READY) ## Apply database migrations (DB=local|docker)
	@cd $(API) && $(API_ENV) uv run alembic upgrade head

migration: migrate ## Generate a migration: make migration m="add payouts"
	@cd $(API) && $(API_ENV) uv run alembic revision --autogenerate --rev-id $(NEXT_MIGRATION) -m "$(m)"

test: $(DB_READY) ## Run API tests in a separate zeld_test database (DB=local|docker)
	@cd $(API) && TEST_DATABASE_URL="$(DB_URL)_test" uv run pytest $(args)

bruno: $(DB_READY) ## Run the Bruno collection against a fresh API in a separate zeld_bruno database (DB=local|docker)
	@DATABASE_URL="$(DB_URL)_bruno" ./scripts/test-bruno.sh

setup-code: ## Print a new one-time code for the setup wizard (DB=local|docker)
	@cd $(API) && $(API_ENV) uv run python -m src.cli setup-code

reset-accountant-password: ## Set a new login password for the accountant (DB=local|docker)
	@cd $(API) && $(API_ENV) uv run python -m src.cli reset-accountant-password

lint: ## Check code style
	@cd $(API) && uv run ruff check . && uv run ruff format --check .

fmt: ## Format code and fix simple issues
	@cd $(API) && uv run ruff check --fix . && uv run ruff format .

wallet-dev: env ## Run the real wallet on testnet locally, data is kept in apps/wallet/data
	@set -a && . ./.env && set +a && cd $(WALLET) && cargo run --release

wallet-build: ## Build the wallet
	@cd $(WALLET) && cargo build --release --locked

wallet-test: ## Run wallet unit tests
	@cd $(WALLET) && cargo test --locked

wallet-lint: ## Check wallet code style
	@cd $(WALLET) && cargo fmt --check && cargo clippy --all-targets --locked -- -D warnings

test-testnet: ## Pay on testnet through the running wallet: make test-testnet account=<uuid>
	@set -a && . ./.env && set +a && cd $(API) && TESTNET_ACCOUNT_ID="$(account)" \
		uv run pytest --noconftest tests/wallet/testnet_check.py -v
