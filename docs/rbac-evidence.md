# RBAC evidence (run 2026-12-15, Flask app on :8000, Postgres from docker compose)

| # | Request | Expected | Got |
|---|---|---|---|
| 1 | anonymous GET / | 302 | 302 |
| 2 | wrong admin password, then GET /admin-test | 302 | 302 |
| 3 | login as a user that doesn't exist | 401 | 401 |
| 4 | admin GET /admin-test | 200 | 200 |
| 5 | richmond_staff GET /admin-test | 403 | 403 |
| 6 | admin GET /branch-stock (admin can't do stock) | 403 | 403 |
| 7 | richmond_staff GET /branch-stock | 200 | 200 |
| 8 | remove 999 (more than in stock) | 400 | 400 |
| 9 | add quantity -5 | 400 | 400 |
| 10 | add unknown SKU | 400 | 400 |
| 11 | richmond_staff cookie after soft-delete | 302 | 302 |

Branch isolation: richmond_staff sees only Richmond rows:
`[{"quantity":10,"sku":"HB-LAP-1001"},{"quantity":4,"sku":"HB-MON-2101"}]`

Row 2 is the login-order fix (it returned 200 before the patch).
Row 11: user reloaded from the DB on every request, so soft-delete is instant.
