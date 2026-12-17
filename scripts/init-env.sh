#!/bin/sh
# SPDX-License-Identifier: AGPL-3.0-or-later
# Create .env from .env.example, then add missing settings and fill empty secrets
set -eu
cd "$(dirname "$0")/.."
umask 077
[ -f .env ] || cp .env.example .env
chmod 600 .env

grep -E '^[A-Z_]+=' .env.example | while IFS= read -r line; do
    grep -q "^${line%%=*}=" .env || printf '%s\n' "$line" >>.env
done

fill() {
    if grep -q "^$1=$" .env; then
        sed -i.bak "s|^$1=\$|$1=$2|" .env && rm -f .env.bak
        echo "Generated $1"
    fi
}
fill FIELD_ENCRYPTION_KEYS "$(head -c 32 /dev/urandom | base64 | tr '+/' '-_' | tr -d '\n')"
fill JWT_SECRET "$(head -c 32 /dev/urandom | od -An -tx1 | tr -d ' \n')"
fill WALLET_TOKEN "$(head -c 32 /dev/urandom | od -An -tx1 | tr -d ' \n')"
