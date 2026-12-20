# SPDX-License-Identifier: AGPL-3.0-or-later
.DEFAULT_GOAL := help
API := apps/api
WALLET := apps/wallet
WEB := apps/web
CLI := cli
# Platforms of the zeld binaries in a release, servers with Docker run Linux or macOS
CLI_PLATFORMS := linux/amd64 linux/arm64 darwin/amd64 darwin/arm64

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
	setup-code reset-accountant-password demo demo-reset wallet-dev wallet-build wallet-test wallet-lint test-testnet \
	web-dev web-lint \
	cli-build cli-test cli-lint cli-release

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

# Docker from make up: the setup code comes from the api container, the script talks to its port
demo: ## Fill a fresh make up installation with demo data, mock wallet only
	@test "$(WALLET_BACKEND)" = mock || (echo "Demo data needs the mock: set WALLET_BACKEND=mock and COMPOSE_PROFILES= in .env, then make down up" && exit 1)
	@code=$$(docker compose exec -T api python -m src.cli setup-code | sed -n 's/^Setup code: //p'); \
		cd $(API) && SETUP_CODE="$$code" ZELD_API="http://127.0.0.1:$(API_PORT)" \
		ZELD_PUBLIC_URL="http://localhost:$(WEB_PORT)" uv run python ../../scripts/demo_seed.py

demo-testnet: ## Payroll demo on the real testnet wallet: ZELD_URL=https://host [INSECURE=1] for an IP install
	@cd $(API) && uv run python ../../scripts/demo_testnet.py --url "$${ZELD_URL:-http://localhost:$(WEB_PORT)}" $(if $(INSECURE),--insecure)

# !Critically dangerous: removes the Docker volumes, so it refuses to run with a real wallet
# !Critically dangerous: never add the wallet-data volume here, it holds the seed of the real wallet
demo-reset: ## Delete the database and the mock wallet of the make up installation and start it empty, mock wallet only
	@test "$(WALLET_BACKEND)" = mock || (echo "demo-reset is only for WALLET_BACKEND=mock" && exit 1)
	docker compose down
	docker volume rm -f zeld_db-data zeld_api-data
	docker compose up -d --build --wait

setup-code: ## Print a new one-time code for the setup wizard (DB=local|docker)
	@cd $(API) && $(API_ENV) uv run python -m src.cli setup-code

reset-accountant-password: ## Set a new login password for the accountant (DB=local|docker)
	@cd $(API) && $(API_ENV) uv run python -m src.cli reset-accountant-password

lint: ## Check code style
	@cd $(API) && uv run ruff check . && uv run ruff format --check .

fmt: ## Format code and fix simple issues
	@cd $(API) && uv run ruff check --fix . && uv run ruff format .

web-dev: ## Run the web app locally with reload, it calls the API on API_PORT
	@cd $(WEB) && API_URL=http://127.0.0.1:$(API_PORT) npm run dev

web-lint: ## Check web app types and code style
	@cd $(WEB) && npm run typecheck && npm run lint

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

cli-build: ## Build the zeld CLI into cli/dist/zeld
	@cd $(CLI) && go build -o dist/zeld .

cli-test: ## Run CLI tests
	@cd $(CLI) && go test ./...

cli-lint: ## Check CLI code style
	@cd $(CLI) && test -z "$$(gofmt -l .)" || (gofmt -l . && exit 1)
	@cd $(CLI) && go vet ./...

# Files of the same name are overwritten, so a new release never mixes with an old one
cli-release: ## Build release files into cli/dist: make cli-release version=v0.1.0
	@test -n "$(version)" || (echo "Pass the version: make cli-release version=v0.1.0" && exit 1)
	@mkdir -p $(CLI)/dist
	@for platform in $(CLI_PLATFORMS); do \
		os=$${platform%/*}; arch=$${platform#*/}; \
		echo "Building zeld-$$os-$$arch"; \
		(cd $(CLI) && CGO_ENABLED=0 GOOS=$$os GOARCH=$$arch go build -trimpath \
			-ldflags "-s -w -X main.version=$(version)" -o dist/zeld-$$os-$$arch .) || exit 1; \
	done
	@# zeld install downloads docker-compose.yml from the release of its own version
	@if [ -f deploy/docker-compose.yml ]; then cp deploy/docker-compose.yml $(CLI)/dist/; \
		else echo "Warning: deploy/docker-compose.yml is missing, zeld install will need --compose"; fi
	@cd $(CLI)/dist && sha256sum zeld-* $$(ls docker-compose.yml 2>/dev/null) > SHA256SUMS && cat SHA256SUMS
