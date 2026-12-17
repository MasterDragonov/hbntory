#!/usr/bin/env bash
# Run from anywhere in the repo, venv active, Docker running:  bash scripts/demo.sh
cd "$(git rev-parse --show-toplevel)"
set -a; source .env; set +a
B=http://localhost:8000
PASS=0; FAIL=0
T="$(mktemp -d)"

check() {  # name want got
  if [ "$2" = "$3" ]; then PASS=$((PASS+1)); printf "  PASS  %-58s %s\n" "$1" "$3"
  else FAIL=$((FAIL+1)); printf "  FAIL  %-58s want %s got %s\n" "$1" "$2" "$3"; fi
}
code()  { curl -s -o /dev/null -w "%{http_code}\n" "$@"; }
sql()   { docker compose exec -T db psql -U "$POSTGRES_USER" -d "$POSTGRES_DB" -qAt -c "$1" 2>&1; }
login() { curl -s -o /dev/null -c "$T/$1" -d "username=$2&password=$3" $B/login; }
wait_http() { for _ in $(seq 1 30); do [ "$(code "$1")" = "200" ] && return 0; sleep 1; done; return 1; }
RICH_QTY="UPDATE stock SET quantity=10 WHERE product_sku='HB-LAP-1001' AND branch_id=(SELECT id FROM branches WHERE name='Richmond');"

cleanup() { pkill -f "flask --app app run" 2>/dev/null; docker compose start product-api >/dev/null 2>&1; }
trap cleanup EXIT

echo "== 1. Infrastructure"
docker compose up -d >/dev/null 2>&1
until docker compose exec -T db pg_isready -U "$POSTGRES_USER" -d "$POSTGRES_DB" >/dev/null 2>&1; do sleep 1; done
wait_http http://localhost:5001/health
check "Product API health (localhost:5001)" 200 "$(code http://localhost:5001/health)"
(cd backoffice && python seed.py >/dev/null 2>&1)
sql "UPDATE users SET is_active=true;" >/dev/null; sql "$RICH_QTY" >/dev/null
check "Seed present: 3 users, 6 stock rows" "3 6" "$(sql 'SELECT (SELECT count(*) FROM users) || chr(32) || (SELECT count(*) FROM stock);')"
check "Passwords stored hashed (pbkdf2), none plain" 3 "$(sql "SELECT count(*) FROM users WHERE password_hash LIKE 'pbkdf2:sha256:%';")"

echo "== 2. Database rejects bad data"
rej() { out="$(sql "$2")"; check "$1" rejected "$(echo "$out" | grep -q "$3" && echo rejected || echo ACCEPTED)"; }
rej "Negative quantity"          "INSERT INTO stock (branch_id, product_sku, quantity) VALUES ((SELECT id FROM branches WHERE name='Richmond'), 'HB-TEST-1', -1);" ck_stock_quantity_non_negative
rej "Duplicate (branch, SKU)"    "INSERT INTO stock (branch_id, product_sku, quantity) VALUES ((SELECT id FROM branches WHERE name='Richmond'), 'HB-LAP-1001', 5);" uq_stock_branch_product
rej "Common user without branch" "INSERT INTO users (username, password_hash, role, is_active) VALUES ('ghost', 'x', 'user', true);" ck_users_common_has_branch
rej "Invalid role"               "INSERT INTO users (username, password_hash, role, branch_id, is_active) VALUES ('boss', 'x', 'superuser', (SELECT id FROM branches WHERE name='Richmond'), true);" ck_users_role

echo "== 3. App + permission matrix"
pkill -f "flask --app app run" 2>/dev/null; sleep 1
(cd backoffice && flask --app app run --port 8000 >/tmp/flask.log 2>&1 &)
wait_http $B/login || { echo "App did not start; see /tmp/flask.log"; exit 1; }
check "Anonymous GET /"                                  302 "$(code $B/)"
login bad admin WRONG
check "Wrong admin password, then /admin/users"           302 "$(code -b $T/bad $B/admin/users)"
check "Login as nonexistent user"                        401 "$(code -d 'username=nobody&password=x' $B/login)"
login admin admin "$ADMIN_PASSWORD"; login rich richmond_staff normaluser
check "Admin GET /admin/users"                            200 "$(code -b $T/admin $B/admin/users)"
check "Common user GET /admin/users"                      403 "$(code -b $T/rich $B/admin/users)"
check "Admin GET /branch-stock (admin can't do stock)"   403 "$(code -b $T/admin $B/branch-stock)"
check "Common user GET /branch-stock"                    200 "$(code -b $T/rich $B/branch-stock)"
check "Branch isolation: Richmond sees no CBD SKU"       0   "$(curl -s -b $T/rich $B/branch-stock | grep -c HB-SWT-6201)"
check "Remove more than in stock"                        400 "$(code -b $T/rich -d 'sku=HB-LAP-1001&quantity=999' $B/remove-stock)"
check "Add negative quantity"                            400 "$(code -b $T/rich -d 'sku=HB-LAP-1001&quantity=-5' $B/add-stock)"
check "Add unknown SKU"                                  400 "$(code -b $T/rich -d 'sku=NOPE-0000&quantity=1' $B/add-stock)"

echo "== 4. Real add/remove round trip"
Q0="$(sql "SELECT quantity FROM stock WHERE product_sku='HB-LAP-1001' AND branch_id=(SELECT id FROM branches WHERE name='Richmond');")"
check "Add 1 (HTTP)"                                     200 "$(code -b $T/rich -d 'sku=HB-LAP-1001&quantity=1' $B/add-stock)"
check "Quantity went up by 1 in the DB"                  $((Q0+1)) "$(sql "SELECT quantity FROM stock WHERE product_sku='HB-LAP-1001' AND branch_id=(SELECT id FROM branches WHERE name='Richmond');")"
check "Remove 1 (HTTP)"                                  200 "$(code -b $T/rich -d 'sku=HB-LAP-1001&quantity=1' $B/remove-stock)"
check "Quantity back to original"                        "$Q0" "$(sql "SELECT quantity FROM stock WHERE product_sku='HB-LAP-1001' AND branch_id=(SELECT id FROM branches WHERE name='Richmond');")"

echo "== 4b. The client cannot choose the branch"
CBD_ID="$(sql "SELECT id FROM branches WHERE name='Melbourne CBD';")"
sql "UPDATE stock SET quantity=4 WHERE product_sku='HB-MON-2101' AND branch_id=(SELECT id FROM branches WHERE name='Richmond'); UPDATE stock SET quantity=7 WHERE product_sku='HB-MON-2101' AND branch_id=$CBD_ID;" >/dev/null
code -b $T/rich -d "sku=HB-MON-2101&quantity=1&branch_id=$CBD_ID" $B/add-stock >/dev/null
check "Forged branch_id ignored (CBD quantity stays 7)"  7 "$(sql "SELECT quantity FROM stock WHERE product_sku='HB-MON-2101' AND branch_id=$CBD_ID;")"
sql "UPDATE stock SET quantity=4 WHERE product_sku='HB-MON-2101' AND branch_id=(SELECT id FROM branches WHERE name='Richmond');" >/dev/null

echo "== 5. Two simultaneous removes of 6 from a stock of 10"
sql "$RICH_QTY" >/dev/null
code -b $T/rich -d 'sku=HB-LAP-1001&quantity=6' $B/remove-stock > $T/r1 &
code -b $T/rich -d 'sku=HB-LAP-1001&quantity=6' $B/remove-stock > $T/r2 &
wait
check "Exactly one wins, one is refused"                 "200 400" "$(cat $T/r1 $T/r2 | sort | tr '\n' ' ' | sed 's/ $//')"
check "Stock ends at 4, never negative"                  4 "$(sql "SELECT quantity FROM stock WHERE product_sku='HB-LAP-1001' AND branch_id=(SELECT id FROM branches WHERE name='Richmond');")"
sql "$RICH_QTY" >/dev/null

echo "== 6. Product API down"
docker compose stop product-api >/dev/null 2>&1
got="$(code -b $T/rich -d 'sku=HB-LAP-1001&quantity=1' $B/add-stock)"
check "Add while Product API is down: clean 503" 503 "$got"
docker compose start product-api >/dev/null 2>&1; wait_http http://localhost:5001/health

echo "== 7. Soft delete mid-session"
login rich2 richmond_staff normaluser
check "Active session works"                             200 "$(code -b $T/rich2 $B/branch-stock)"
sql "UPDATE users SET is_active=false WHERE username='richmond_staff';" >/dev/null
check "Same cookie after soft-delete is rejected"        302 "$(code -b $T/rich2 $B/branch-stock)"
check "Soft-deleted user cannot log in again"            401 "$(code -d 'username=richmond_staff&password=normaluser' $B/login)"
sql "UPDATE users SET is_active=true;" >/dev/null

echo "== 8. Admin user management"
RICH_ID="$(sql "SELECT id FROM users WHERE username='richmond_staff';")"
ADMIN_ID="$(sql "SELECT id FROM users WHERE username='admin';")"
RICH_BRANCH="$(sql "SELECT id FROM branches WHERE name='Richmond';")"
sql "DELETE FROM users WHERE username IN ('tmp_demo_user','evil');" >/dev/null
for p in /admin/users /admin/users/new /admin/users/$RICH_ID/edit /admin/users/$RICH_ID/password; do
  check "Common user GET $p" 403 "$(code -b $T/rich $B$p)"
done
check "Common user POST create-user is refused"          403 "$(code -b $T/rich -d "username=evil&password=x&branch_id=$RICH_BRANCH" $B/admin/users/new)"
sql "DELETE FROM users WHERE username='evil';" >/dev/null
check "Anonymous GET /admin/users"                       302 "$(code $B/admin/users)"
check "Admin GET /admin/users"                           200 "$(code -b $T/admin $B/admin/users)"
check "Admin account cannot be edited"                   403 "$(code -b $T/admin $B/admin/users/$ADMIN_ID/edit)"
check "Admin creates a user"                             302 "$(code -b $T/admin -d "username=tmp_demo_user&password=demo-pass-1&branch_id=$CBD_ID" $B/admin/users/new)"
NEW_ID="$(sql "SELECT id FROM users WHERE username='tmp_demo_user';")"
check "New user's password hash is pbkdf2:sha256"        1   "$(sql "SELECT count(*) FROM users WHERE id=$NEW_ID AND password_hash LIKE 'pbkdf2:sha256:%';")"
check "New user can log in"                              302 "$(code -d 'username=tmp_demo_user&password=demo-pass-1' $B/login)"
STOCK_BEFORE="$(sql "SELECT count(*) || '/' || coalesce(sum(quantity),0) FROM stock;")"
check "Admin reassigns the user to Richmond"             302 "$(code -b $T/admin -d "username=tmp_demo_user&branch_id=$RICH_BRANCH" $B/admin/users/$NEW_ID/edit)"
check "User's branch changed"                            "$RICH_BRANCH" "$(sql "SELECT branch_id FROM users WHERE id=$NEW_ID;")"
check "Stock rows untouched by the reassignment"         "$STOCK_BEFORE" "$(sql "SELECT count(*) || '/' || coalesce(sum(quantity),0) FROM stock;")"
check "Admin resets the password"                        302 "$(code -b $T/admin -d "password=new-pass-2&confirm=new-pass-2" $B/admin/users/$NEW_ID/password)"
check "Old password no longer works"                     401 "$(code -d 'username=tmp_demo_user&password=demo-pass-1' $B/login)"
check "New password works"                               302 "$(code -d 'username=tmp_demo_user&password=new-pass-2' $B/login)"
sql "DELETE FROM users WHERE username='tmp_demo_user';" >/dev/null

echo "== 9. Soft delete (deactivate)"
sql "DELETE FROM users WHERE username='tmp_soft';" >/dev/null
code -b $T/admin -d "username=tmp_soft&password=soft-pass-1&branch_id=$CBD_ID" $B/admin/users/new >/dev/null
SOFT_ID="$(sql "SELECT id FROM users WHERE username='tmp_soft';")"
login soft tmp_soft soft-pass-1
check "User works before deactivation"                   200 "$(code -b $T/soft $B/branch-stock)"
STOCK_SNAP="$(sql "SELECT count(*) || '/' || coalesce(sum(quantity),0) FROM stock;")"
check "Anonymous POST deactivate"                        302 "$(code -X POST $B/admin/users/$SOFT_ID/deactivate)"
check "Common user POST deactivate"                      403 "$(code -b $T/rich -X POST $B/admin/users/$SOFT_ID/deactivate)"
check "Still active after those refusals"                1   "$(sql "SELECT count(*) FROM users WHERE id=$SOFT_ID AND is_active;")"
check "Admin account cannot be deactivated"              403 "$(code -b $T/admin -X POST $B/admin/users/$ADMIN_ID/deactivate)"
check "Admin deactivates the user"                       302 "$(code -b $T/admin -X POST $B/admin/users/$SOFT_ID/deactivate)"
check "Row kept, flag off (soft, not hard delete)"       1   "$(sql "SELECT count(*) FROM users WHERE id=$SOFT_ID AND is_active=false;")"
check "That user's open session is rejected"             302 "$(code -b $T/soft $B/branch-stock)"
check "Deactivated user cannot log in"                   401 "$(code -d 'username=tmp_soft&password=soft-pass-1' $B/login)"
check "Stock untouched by deactivation"                  "$STOCK_SNAP" "$(sql "SELECT count(*) || '/' || coalesce(sum(quantity),0) FROM stock;")"
sql "DELETE FROM users WHERE username='tmp_soft';" >/dev/null

echo; echo "RESULT: $PASS passed, $FAIL failed"
[ "$FAIL" -eq 0 ]
