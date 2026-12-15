#!/usr/bin/env bash
# Usage: bash scripts/sabotage.sh N      (N = 1..5), venv active, Docker up
cd "$(git rev-parse --show-toplevel)"
[ -f scripts/demo.sh ] || { echo "scripts/demo.sh is missing; sabotage needs it."; exit 1; }
N="$1"
case "$N" in
  1) F=backoffice/auth.py
     OLD='if user and user.is_active and check_password_hash(user.password_hash, password):'
     NEW='if user:'
     WHAT="login no longer checks the password or is_active" ;;
  2) F=backoffice/auth.py
     OLD='if user is None or not user.is_active:'
     NEW='if user is None:'
     WHAT="load_current_user ignores soft-delete" ;;
  3) F=backoffice/auth.py
     OLD='g.user.role != ROLE_COMMON'
     NEW='False'
     WHAT="common_required lets everyone through, including the admin" ;;
  4) F=backoffice/stock_routes.py
     OLD='new_qty = fn(g.user.branch_id, sku, qty)'
     NEW='new_qty = fn(int(request.form.get("branch_id", g.user.branch_id)), sku, qty)'
     WHAT="the branch can now come from the request" ;;
  5) F=backoffice/stock.py
     OLD='.with_for_update()'
     NEW=''
     WHAT="rows are no longer locked during updates" ;;
  *) echo "usage: bash scripts/sabotage.sh 1..5"; exit 1 ;;
esac

git diff --quiet -- "$F" || { echo "Uncommitted changes in $F. Commit or stash first."; exit 1; }
python3 - "$F" "$OLD" "$NEW" <<'PY' || exit 1
import sys
from pathlib import Path
f, old, new = sys.argv[1:4]
p = Path(f); s = p.read_text()
if old not in s:
    sys.exit(f"Could not find the line to sabotage in {f}; the file differs from what I expected.")
p.write_text(s.replace(old, new))
PY
trap 'git checkout -- "$F"; echo; echo "restored $F"' EXIT

echo "SABOTAGE $N in $F: $WHAT"
bash scripts/demo.sh 2>&1 | grep -E "FAIL|RESULT|No such|not found|Error"
