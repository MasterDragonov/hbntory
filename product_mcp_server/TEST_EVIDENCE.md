# Product MCP Server — Phase 1 Test Evidence

- **Service Endpoint (Local):** `http://localhost:8001/mcp`
- **Service Endpoint (Docker):** `http://product_mcp_server:8001/mcp`
- **Transport:** Streamable HTTP (`streamable-http`)

## Test Run 1: External Product API Online (Catalog + 404 + Backoffice Fallback)
```text
Available Tools: ['list_products', 'get_product_details', 'check_product_stock', 'get_branch_stock', 'check_shopping_list']

--- Testing list_products ---
Showing 5 of 39 matching products:
- ID: 4 | SKU: HB-MON-2102 | Name: 24 inch Compact Monitor | Category: Displays | Price: $169.99
- ID: 3 | SKU: HB-MON-2101 | Name: 27 inch Lab Monitor | Category: Displays | Price: $229.5
- ID: 13 | SKU: HB-SWT-6201 | Name: 8-Port Managed Switch | Category: Networking | Price: $89.0
- ID: 37 | SKU: HB-SCN-1601 | Name: Barcode Scanner USB | Category: Operations | Price: $69.0
- ID: 29 | SKU: HB-DEV-1113 | Name: Breadboard Pack | Category: Development Kits | Price: $12.5

--- Testing get_product_details (Valid) ---
Product ID: 1
SKU: HB-LAP-1001
Name: Holberton Student Laptop 14
Category: Laptops
Unit Price: $799.0
Status: Active
Supplier: Holberton Tools Co.
Tags: student, portable, linux-ready
Description: Training catalog item for HBntory integration: holberton student laptop 14.

--- Testing get_product_details (404) ---
Error: Product 'INVALID-999' was not found in the supplier catalog.

--- Testing check_product_stock (HB-LAP-1001) ---
Error: Backoffice stock service is currently unavailable.

--- Testing get_branch_stock (branch_id=1) ---
Error: Backoffice stock service is currently unavailable.

--- Testing check_shopping_list ---
Error: Backoffice stock service is currently unavailable.
```

## Test Run 2: External Product API Offline (Connection Failure Handling)
```text
Available Tools: ['list_products', 'get_product_details', 'check_product_stock', 'get_branch_stock', 'check_shopping_list']

--- Testing list_products ---
Error: External product catalog service is currently unavailable.

--- Testing get_product_details (Valid) ---
Error: External product catalog service is currently unavailable.

--- Testing get_product_details (404) ---
Error: External product catalog service is currently unavailable.

--- Testing check_product_stock (HB-LAP-1001) ---
Error: Backoffice stock service is currently unavailable.

--- Testing get_branch_stock (branch_id=1) ---
Error: Backoffice stock service is currently unavailable.

--- Testing check_shopping_list ---
Error: Backoffice stock service is currently unavailable.
```

## Test Run 3: Full Docker Integration (Live Product API + Seeded Postgres DB)
```text
1. Registered Tools: ['list_products', 'get_product_details', 'check_product_stock', 'get_branch_stock', 'check_shopping_list']

2. --- Testing list_products (limit=3) ---
Showing 3 of 39 matching products:
- ID: 4 | SKU: HB-MON-2102 | Name: 24 inch Compact Monitor | Category: Displays | Price: $169.99
- ID: 3 | SKU: HB-MON-2101 | Name: 27 inch Lab Monitor | Category: Displays | Price: $229.5
- ID: 13 | SKU: HB-SWT-6201 | Name: 8-Port Managed Switch | Category: Networking | Price: $89.0

3. --- Testing get_product_details (Valid: HB-LAP-1001) ---
Product ID: 1
SKU: HB-LAP-1001
Name: Holberton Student Laptop 14
Category: Laptops
Unit Price: $799.0
Status: Active
Supplier: Holberton Tools Co.
Tags: student, portable, linux-ready
Description: Training catalog item for HBntory integration: holberton student laptop 14.

4. --- Testing get_product_details (404: INVALID-999) ---
Error: Product 'INVALID-999' was not found in the supplier catalog.

5. --- Testing check_product_stock (sku='HB-LAP-1001') ---
Stock levels for SKU 'HB-LAP-1001':
- Branch 2 (Richmond): 10 units

6. --- Testing get_branch_stock (branch_id=1) ---
Inventory for Branch 1 (Melbourne CBD):
- SKU HB-MON-2101: 7 units
- SKU HB-SWT-6201: 3 units

7. --- Testing get_branch_stock (branch_id=999) ---
Error: Branch ID '999' was not found.

8. --- Testing check_shopping_list ---
Branches with ALL items in stock:
- Branch 2 (Richmond): All items in stock [HB-LAP-1001 (10), HB-MON-2101 (4)]

Branches with partial stock:
- Branch 1 (Melbourne CBD): Missing HB-LAP-1001
```
