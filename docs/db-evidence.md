# Database evidence (generated 2026-12-15)

## Users: roles, branches, hash prefixes (no plain-text passwords)
```
    username    | role  | branch_id |   hash_start   
----------------+-------+-----------+----------------
 admin          | admin |           | pbkdf2:sha256:
 richmond_staff | user  |         2 | pbkdf2:sha256:
 cbd_staff      | user  |         1 | pbkdf2:sha256:
(3 rows)
```

## Stock: branch + SKU + quantity only (no product details)
```
     name      | product_sku | quantity 
---------------+-------------+----------
 Melbourne CBD | HB-MON-2101 |        7
 Melbourne CBD | HB-SWT-6201 |        3
 Richmond      | HB-LAP-1001 |       10
 Richmond      | HB-MON-2101 |        4
 St Kilda      | HB-MON-2102 |        0
 St Kilda      | HB-OLD-1301 |        2
(6 rows)
```

## Rules enforced by the database (each insert below must be REJECTED)

Negative quantity:
```
ERROR:  new row for relation "stock" violates check constraint "ck_stock_quantity_non_negative"
DETAIL:  Failing row contains (9, 2, HB-TEST-1, -1).
```

Duplicate (branch, SKU):
```
ERROR:  duplicate key value violates unique constraint "uq_stock_branch_product"
DETAIL:  Key (branch_id, product_sku)=(2, HB-LAP-1001) already exists.
```

Common user without a branch:
```
ERROR:  new row for relation "users" violates check constraint "ck_users_common_has_branch"
DETAIL:  Failing row contains (6, ghost, x, user, null, t).
```

Invalid role:
```
ERROR:  new row for relation "users" violates check constraint "ck_users_role"
DETAIL:  Failing row contains (7, boss, x, superuser, 2, t).
```
