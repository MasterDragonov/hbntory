## Product MCP Server (`product_mcp_server`)

The **Product MCP Server** acts as the standardized bridge between the AI Query Service (`ai_service`), the External Product Catalog API (`product-api`), and the local PostgreSQL inventory database (`db`). It runs over **Streamable HTTP** (`http://0.0.0`) using the Python MCP v2 SDK.

### Exposed MCP Tools

| Tool Name | Parameters | Data Source | Description |
| :--- | :--- | :--- | :--- |
| `list_products` | `query: str = ""`, `limit: int = 20` | External Product API | Lists or searches active catalog products by name, SKU, description, or tag. |
| `get_product_details` | `identifier: str` | External Product API | Retrieves full product metadata (price, supplier, status, description) by ID or SKU. |
| `check_product_stock` | `sku: str` | PostgreSQL (`read-only`) | Returns current stock quantities for a given SKU across all store branches. |
| `get_branch_stock` | `branch_id: int` | PostgreSQL (`read-only`) | Lists all product SKUs and stock counts recorded at a specific branch. |
| `check_shopping_list` | `skus: list[str]` | PostgreSQL (`read-only`) | Evaluates a list of SKUs to identify branches with full or partial stock availability (`quantity > 0`). |

### Environment Variables

Configure these variables in `product_mcp_server/.env` (for local runs) or via `docker-compose.yml`:

| Variable | Default (Local) | Docker Compose Value | Purpose |
| :--- | :--- | :--- | :--- |
| `MCP_PORT` | `8001` | `8001` | Port on which the MCP HTTP server listens. |
| `PRODUCT_API_URL` | `http://localhost:5001` | `http://product-api:5000` | Base URL for the external supplier catalog API. |
| `DATABASE_URL` | `postgresql://hbntory:hbntory_pass@localhost:5432/hbntory_db` | `postgresql://${POSTGRES_USER}:${POSTGRES_PASSWORD}@db:5432/${POSTGRES_DB}` | Read-only PostgreSQL connection string for branch stock lookups. |

### Running & Testing Locally

1. **Start via Docker Compose (Recommended):**
   ```bash
   sudo docker-compose up -d --build product_mcp_server
   ```
   * **Local Endpoint:** `http://localhost:8001/mcp`
   * **Internal Docker Endpoint:** `http://product_mcp_server:8001/mcp`

2. **Run Automated `pytest` Suite:**
   Ensure `db` and `product-api` are running and seeded, then execute:
   ```bash
   cd product_mcp_server
   python3 -m venv .venv
   source .venv/bin/activate
   pip install -r requirements.txt
   pytest -v
   ```

