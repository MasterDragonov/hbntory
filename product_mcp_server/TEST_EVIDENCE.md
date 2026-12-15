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
