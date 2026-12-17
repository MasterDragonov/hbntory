# Schema registry (update on EVERY schema change)

## branches
id PK | name UNIQUE NOT NULL

## users
id PK | username UNIQUE NOT NULL | password_hash NOT NULL (Werkzeug PBKDF2-SHA256, salted)
role NOT NULL ('admin' | 'user')  CHECK ck_users_role
branch_id FK -> branches.id (NULL only for admin)  CHECK ck_users_common_has_branch
is_active NOT NULL default true (false = soft-deleted: cannot log in, open sessions die immediately)

## stock
id PK | branch_id FK -> branches.id NOT NULL
product_sku NOT NULL (SKU from the external Product API, e.g. HB-LAP-1001; nothing else about the product)
quantity INT NOT NULL default 0  CHECK ck_stock_quantity_non_negative (>= 0)
UNIQUE (branch_id, product_sku)  uq_stock_branch_product

## Rules
- The DB never stores product names, descriptions, prices, images or metadata.
- The Product API hides discontinued products unless include_discontinued=true.
  Stock may reference a discontinued SKU (seeded: HB-OLD-1301); consumers must handle it.
- Admin never manages stock (403). Common users only touch their own branch (403).

## Database roles
- hbntory (owner): used by the backoffice, full access.
- mcp_readonly: used by the MCP server only. SELECT on stock and branches. No access to users (password hashes), no writes, no DDL.
  Created by db/create_readonly_role.sql via scripts/create_readonly_role.sh (run after seed.py: the tables must exist).
