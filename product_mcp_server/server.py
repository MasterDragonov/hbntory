import os
import httpx
from dotenv import load_dotenv
from mcp.server.mcpserver import MCPServer
from sqlalchemy import bindparam, create_engine, text
from sqlalchemy.exc import SQLAlchemyError

load_dotenv()

MCP_PORT = int(os.getenv("MCP_PORT", 8001))
PRODUCT_API_URL = os.getenv("PRODUCT_API_URL", "http://localhost:5001").rstrip("/")
BACKOFFICE_API_URL = os.getenv("BACKOFFICE_API_URL", "http://localhost:8002").rstrip("/")
DATABASE_URL = os.getenv(
    "DATABASE_URL",
    "postgresql://hbntory:hbntory_pass@localhost:5432/hbntory_db",
)

engine = create_engine(DATABASE_URL, pool_pre_ping=True)

# Initialize FastMCP on 0.0.0.0 so Docker containers can reach it
mcp = MCPServer("ProductCatalogServer")


@mcp.tool()
async def list_products(query: str = "", limit: int = 20) -> str:
    """List or search active products from the external supplier catalog.
    
    Args:
        query: Optional search term to filter by name, SKU, description, or tag.
        limit: Maximum number of products to return (1 to 100).
    """
    url = f"{PRODUCT_API_URL}/api/v1/products"
    params = {"limit": max(1, min(limit, 100))}
    if query.strip():
        params["q"] = query.strip()

    try:
        async with httpx.AsyncClient(timeout=5.0) as client:
            response = await client.get(url, params=params)
            response.raise_for_status()
            payload = response.json()

        products = payload.get("results", [])
        total_count = payload.get("count", len(products))

        if not products:
            if query.strip():
                return f"No active products found matching '{query}'."
            return "No products are currently available in the catalog."

        lines = [f"Showing {len(products)} of {total_count} matching products:"]
        for p in products:
            p_id = p.get("id", "N/A")
            sku = p.get("sku", "N/A")
            name = p.get("name", "Unknown")
            price = p.get("unit_price", "N/A")
            category = p.get("category", "N/A")
            lines.append(
                f"- ID: {p_id} | SKU: {sku} | Name: {name} | Category: {category} | Price: ${price}"
            )

        return "\n".join(lines)

    except httpx.ConnectError:
        return "Error: External product catalog service is currently unavailable."
    except httpx.TimeoutException:
        return "Error: Request to the external product catalog service timed out."
    except httpx.HTTPStatusError as e:
        if e.response.status_code == 503:
            return "Error: External supplier catalog reported service unavailable (503)."
        return f"Error: External product catalog returned HTTP {e.response.status_code}."
    except Exception as e:
        return f"Error: Unexpected failure retrieving products ({str(e)})."


@mcp.tool()
async def get_product_details(identifier: str) -> str:
    """Retrieve full catalog details for a single product by its product ID or SKU (e.g., 'HB-LAP-1001')."""
    clean_id = identifier.strip()
    if not clean_id:
        return "Error: A product ID or SKU is required."

    url = f"{PRODUCT_API_URL}/api/v1/products/{clean_id}"
    try:
        async with httpx.AsyncClient(timeout=5.0) as client:
            response = await client.get(url)

            if response.status_code == 404:
                return f"Error: Product '{clean_id}' was not found in the supplier catalog."

            response.raise_for_status()
            p = response.json()

        supplier = p.get("supplier") or {}
        supplier_name = supplier.get("name", p.get("supplier_id", "N/A"))
        tags = ", ".join(p.get("tags", [])) or "None"
        status = "Discontinued" if p.get("discontinued") else "Active"

        return (
            f"Product ID: {p.get('id', clean_id)}\n"
            f"SKU: {p.get('sku', 'N/A')}\n"
            f"Name: {p.get('name', 'Unknown')}\n"
            f"Category: {p.get('category', 'N/A')}\n"
            f"Unit Price: ${p.get('unit_price', 'N/A')}\n"
            f"Status: {status}\n"
            f"Supplier: {supplier_name}\n"
            f"Tags: {tags}\n"
            f"Description: {p.get('description', 'No description available.')}"
        )

    except httpx.ConnectError:
        return "Error: External product catalog service is currently unavailable."
    except httpx.TimeoutException:
        return "Error: Request to the external product catalog service timed out."
    except httpx.HTTPStatusError as e:
        if e.response.status_code == 503:
            return "Error: External supplier catalog reported service unavailable (503)."
        return f"Error: External product catalog returned HTTP {e.response.status_code}."
    except Exception as e:
        return f"Error: Unexpected failure retrieving product details ({str(e)})."

@mcp.tool()
def check_product_stock(sku: str) -> str:
    """Check stock quantities across all store branches for a specific product SKU (e.g., 'HB-LAP-1001')."""
    clean_sku = sku.strip().upper()
    query = text("""
        SELECT b.id AS branch_id, b.name AS branch_name, s.quantity
        FROM stock s
        JOIN branches b ON s.branch_id = b.id
        WHERE UPPER(s.product_sku) = :sku
        ORDER BY b.name
    """)
    try:
        with engine.connect() as conn:
            rows = conn.execute(query, {"sku": clean_sku}).mappings().all()

        if not rows:
            return f"No stock records found for SKU '{clean_sku}' at any branch."

        lines = [f"Stock levels for SKU '{clean_sku}':"]
        for row in rows:
            lines.append(f"- Branch {row['branch_id']} ({row['branch_name']}): {row['quantity']} units")
        return "\n".join(lines)

    except SQLAlchemyError as e:
        return f"Error: Database query failed while checking product stock ({e.__class__.__name__})."


@mcp.tool()
def get_branch_stock(branch_id: int) -> str:
    """List all product SKUs and stock quantities available at a specific store branch."""
    query = text("""
        SELECT b.name AS branch_name, s.product_sku, s.quantity
        FROM branches b
        LEFT JOIN stock s ON b.id = s.branch_id
        WHERE b.id = :branch_id
        ORDER BY s.product_sku
    """)
    try:
        with engine.connect() as conn:
            rows = conn.execute(query, {"branch_id": branch_id}).mappings().all()

        if not rows:
            return f"Error: Branch ID '{branch_id}' was not found."

        branch_name = rows[0]["branch_name"]
        items = [r for r in rows if r["product_sku"] is not None]

        if not items:
            return f"Branch {branch_id} ({branch_name}) currently has no recorded stock."

        lines = [f"Inventory for Branch {branch_id} ({branch_name}):"]
        for item in items:
            lines.append(f"- SKU {item['product_sku']}: {item['quantity']} units")
        return "\n".join(lines)

    except SQLAlchemyError as e:
        return f"Error: Database query failed while fetching branch stock ({e.__class__.__name__})."


@mcp.tool()
def check_shopping_list(skus: list[str]) -> str:
    """Check which branches have all requested product SKUs in stock (quantity > 0)."""
    clean_skus = list({s.strip().upper() for s in skus if s.strip()})
    if not clean_skus:
        return "Error: Please provide at least one product SKU in the shopping list."

    query = text("""
        SELECT b.id AS branch_id, b.name AS branch_name, UPPER(s.product_sku) AS sku, s.quantity
        FROM branches b
        JOIN stock s ON b.id = s.branch_id
        WHERE UPPER(s.product_sku) IN :skus AND s.quantity > 0
    """).bindparams(bindparam("skus", expanding=True))
    try:
        with engine.connect() as conn:
            rows = conn.execute(query, {"skus": tuple(clean_skus)}).mappings().all()

        branch_inventory: dict[int, dict] = {}
        for row in rows:
            b_id = row["branch_id"]
            if b_id not in branch_inventory:
                branch_inventory[b_id] = {"name": row["branch_name"], "items": {}}
            branch_inventory[b_id]["items"][row["sku"]] = row["quantity"]

        full_matches = []
        partial_matches = []

        for b_id, data in branch_inventory.items():
            found = data["items"]
            missing = [s for s in clean_skus if s not in found]
            if not missing:
                detail = ", ".join(f"{s} ({qty})" for s, qty in found.items())
                full_matches.append(f"- Branch {b_id} ({data['name']}): All items in stock [{detail}]")
            else:
                partial_matches.append(f"- Branch {b_id} ({data['name']}): Missing {', '.join(missing)}")

        if not full_matches and not partial_matches:
            return "None of the requested items are currently in stock at any branch."

        output = []
        if full_matches:
            output.append("Branches with ALL items in stock:\n" + "\n".join(full_matches))
        else:
            output.append("No single branch has every item in stock.")

        if partial_matches:
            output.append("\nBranches with partial stock:\n" + "\n".join(partial_matches))

        return "\n".join(output)

    except SQLAlchemyError as e:
        return f"Error: Database query failed while evaluating shopping list ({e.__class__.__name__})."


if __name__ == "__main__":
    # Runs the MCP server over HTTP/SSE at http://0.0.0
    mcp.run(transport="streamable-http", host="0.0.0.0", port=MCP_PORT)
