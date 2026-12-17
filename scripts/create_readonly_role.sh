#!/usr/bin/env bash
# Run on your Mac from anywhere in the repo, Docker up, tables seeded:
#   bash scripts/create_readonly_role.sh
cd "$(git rev-parse --show-toplevel)"
set -a; source .env; set +a
PW="${MCP_READONLY_PASSWORD:-mcp-readonly-dev}"
docker compose exec -T db psql -U "$POSTGRES_USER" -d "$POSTGRES_DB" \
  -v ON_ERROR_STOP=1 -v mcp_pw="$PW" < db/create_readonly_role.sql \
  && echo "mcp_readonly role ready"
