#!/usr/bin/env bash
# Run on your Mac from anywhere in the repo, Docker up:
#   bash scripts/test_readonly_role.sh
cd "$(git rev-parse --show-toplevel)"
set -a; source .env; set +a
PW="${MCP_READONLY_PASSWORD:-mcp-readonly-dev}"
PASS=0; FAIL=0
q() { docker compose exec -T -e PGPASSWORD="$PW" db psql -U mcp_readonly -d "$POSTGRES_DB" -qAt -c "$1" 2>&1; }
allowed() {  # name sql
  out="$(q "$2")"
  if echo "$out" | grep -qiE "error|denied"; then FAIL=$((FAIL+1)); printf "  FAIL  %-40s %s\n" "$1" "$out"
  else PASS=$((PASS+1)); printf "  PASS  %-40s allowed (%s)\n" "$1" "$out"; fi
}
denied() {   # name sql
  out="$(q "$2")"
  if echo "$out" | grep -qiE "permission denied|must be owner"; then PASS=$((PASS+1)); printf "  PASS  %-40s refused\n" "$1"
  else FAIL=$((FAIL+1)); printf "  FAIL  %-40s NOT refused: %s\n" "$1" "$out"; fi
}
echo "== mcp_readonly can read what the AI needs"
allowed "SELECT on stock"                "SELECT count(*) FROM stock;"
allowed "SELECT on branches"             "SELECT count(*) FROM branches;"
echo "== mcp_readonly can do nothing else"
denied  "INSERT into stock"              "INSERT INTO stock (branch_id, product_sku, quantity) VALUES (1, 'HB-X', 1);"
denied  "UPDATE stock"                   "UPDATE stock SET quantity = 999;"
denied  "DELETE from stock"              "DELETE FROM stock;"
denied  "read users (password hashes)"   "SELECT * FROM users;"
denied  "DROP TABLE stock"               "DROP TABLE stock;"
denied  "CREATE TABLE"                   "CREATE TABLE x (id int);"
echo; echo "RESULT: $PASS passed, $FAIL failed"
[ "$FAIL" -eq 0 ]
