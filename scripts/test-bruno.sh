#!/bin/sh
# SPDX-License-Identifier: AGPL-3.0-or-later
# Run the whole Bruno collection against a fresh API: its own database, mock wallet and port
set -eu
cd "$(dirname "$0")/../apps/api"

case "$DATABASE_URL" in
*_bruno) ;;
*) echo "DATABASE_URL must end with _bruno, this database is recreated" >&2 && exit 1 ;;
esac

PORT=8011
WORK_DIR=$(mktemp -d)
export WALLET_BACKEND=mock WALLET_MOCK_STATE_FILE="$WORK_DIR/wallet.json" ZNS_BACKEND=mock ENVIRONMENT=development

uv run python - <<'PYTHON'
import asyncio
import os

import asyncpg


async def recreate_database() -> None:
    server, _, name = os.environ["DATABASE_URL"].rpartition("/")
    connection = await asyncpg.connect(f"{server}/postgres")
    await connection.execute(f'DROP DATABASE IF EXISTS "{name}"')
    await connection.execute(f'CREATE DATABASE "{name}"')
    await connection.close()


asyncio.run(recreate_database())
PYTHON
uv run alembic upgrade head

.venv/bin/uvicorn src.main:app --port "$PORT" >"$WORK_DIR/api.log" 2>&1 &
API_PID=$!
trap 'kill "$API_PID" 2>/dev/null; rm -rf "$WORK_DIR"' EXIT

tries=0
until curl -fsS "http://127.0.0.1:$PORT/api/health" >/dev/null 2>&1; do
    tries=$((tries + 1))
    if [ "$tries" -gt 50 ] || ! kill -0 "$API_PID" 2>/dev/null; then
        cat "$WORK_DIR/api.log" >&2
        exit 1
    fi
    sleep 0.2
done
SETUP_CODE=$(uv run python -m src.cli setup-code | sed -n 's/^Setup code: //p')

cd ../zeld-bruno
npx --yes @usebruno/cli@4.4.0 run -r --env local --noproxy \
    --env-var baseUrl="http://127.0.0.1:$PORT" --env-var setupCode="$SETUP_CODE"
