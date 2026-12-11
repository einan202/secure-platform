#!/usr/bin/env bash
# Creates .env from .env.example with random secrets. Never overwrites an existing .env.
set -euo pipefail
cd "$(dirname "$0")/.."
[ -e .env ] && { echo ".env already exists, leaving it unchanged."; exit 0; }

# A database keeps the user, name and password it was created with, so new random ones would not open it.
project="${COMPOSE_PROJECT_NAME:-$(basename "$PWD" | tr '[:upper:]' '[:lower:]' | tr -cd 'a-z0-9_-')}"
docker info >/dev/null 2>&1 || { echo "Start Docker first: it is needed to check for an existing database." >&2; exit 1; }
if [ -n "$(docker volume ls -q --filter "label=com.docker.compose.project=$project" --filter "label=com.docker.compose.volume=db-data")" ]; then
  cat >&2 <<MESSAGE
A database for project "$project" already exists, so .env was not created.
 - To keep its data, restore the .env it was created with.
 - To delete it and start over:  (cd / && docker compose -p $project down -v)
MESSAGE
  exit 1
fi

random() { openssl rand -hex "$1"; }
# The prefix guarantees the lower, upper, number and special character rule.
password() { echo "Pw1!$(random 8)"; }

umask 077
sed -e "s|^POSTGRES_USER=.*|POSTGRES_USER=app_$(random 4)|" \
    -e "s|^POSTGRES_DB=.*|POSTGRES_DB=db_$(random 4)|" \
    -e "s|^POSTGRES_PASSWORD=.*|POSTGRES_PASSWORD=$(random 24)|" \
    -e "s|^JWT_SECRET=.*|JWT_SECRET=$(random 32)|" \
    -e "s|^SEED_ADMIN_PASSWORD=.*|SEED_ADMIN_PASSWORD=$(password)|" \
    -e "s|^SEED_ANALYST_PASSWORD=.*|SEED_ANALYST_PASSWORD=$(password)|" \
    -e "s|^SEED_VIEWER_PASSWORD=.*|SEED_VIEWER_PASSWORD=$(password)|" \
    .env.example > .env
echo "Created .env. The seeded users' passwords are in it (SEED_*_PASSWORD)."
