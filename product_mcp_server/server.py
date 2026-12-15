import os
import httpx
from dotenv import load_dotenv
from mcp.server.mcpserver import MCPServer

load_dotenv()

MCP_PORT = int(os.getenv("MCP_PORT", 8001))
PRODUCT_API_URL = os.getenv("PRODUCT_API_URL", "http://localhost:5001").rstrip("/")
BACKOFFICE_API_URL = os.getenv("BACKOFFICE_API_URL", "http://localhost:8002").rstrip("/")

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
async def check_product_stock(product_id: str) -> str:
    """Check stock quantities across all store branches for a specific product ID."""
    url = f"{BACKOFFICE_API_URL}/internal/stock/product/{product_id}"
    try:
        async with httpx.AsyncClient(timeout=5.0) as client:
            response = await client.get(url)
            if response.status_code == 404:
                return f"No stock records found for product ID '{product_id}'."
            response.raise_for_status()
            records = response.json()

        if not records:
            return f"Product ID '{product_id}' has zero stock across all branches."

        lines = [f"Stock levels for Product ID '{product_id}':"]
        for r in records:
            lines.append(f"- Branch {r['branch_id']} ({r.get('branch_name', 'Unknown')}): {r['quantity']} units")
        return "\n".join(lines)

    except httpx.ConnectError:
        return "Error: Backoffice stock service is currently unavailable."
    except httpx.TimeoutException:
        return "Error: Request to the Backoffice stock service timed out."
    except httpx.HTTPStatusError as e:
        return f"Error: Backoffice service returned HTTP {e.response.status_code}."


@mcp.tool()
async def get_branch_stock(branch_id: int) -> str:
    """List all products and stock quantities available at a specific store branch."""
    url = f"{BACKOFFICE_API_URL}/internal/stock/branch/{branch_id}"
    try:
        async with httpx.AsyncClient(timeout=5.0) as client:
            response = await client.get(url)
            if response.status_code == 404:
                return f"Error: Branch ID '{branch_id}' was not found."
            response.raise_for_status()
            data = response.json()

        items = data.get("items", [])
        branch_name = data.get("branch_name", f"Branch {branch_id}")

        if not items:
            return f"{branch_name} currently has no recorded stock."

        lines = [f"Inventory for {branch_name} (ID: {branch_id}):"]
        for item in items:
            lines.append(f"- Product ID {item['product_id']}: {item['quantity']} units")
        return "\n".join(lines)

    except httpx.ConnectError:
        return "Error: Backoffice stock service is currently unavailable."
    except httpx.TimeoutException:
        return "Error: Request to the Backoffice stock service timed out."
    except httpx.HTTPStatusError as e:
        return f"Error: Backoffice service returned HTTP {e.response.status_code}."


@mcp.tool()
async def check_shopping_list(product_ids: list[str]) -> str:
    """Check which branches have all requested product IDs in stock (quantity > 0)."""
    if not product_ids:
        return "Error: Please provide at least one product ID in the shopping list."

    url = f"{BACKOFFICE_API_URL}/internal/stock/shopping-list"
    try:
        async with httpx.AsyncClient(timeout=5.0) as client:
            response = await client.post(url, json={"product_ids": list(set(product_ids))})
            response.raise_for_status()
            result = response.json()

        full_matches = result.get("full_matches", [])
        partial_matches = result.get("partial_matches", [])

        if not full_matches and not partial_matches:
            return "None of the requested items are currently in stock at any branch."

        output = []
        if full_matches:
            lines = [f"- Branch {b['branch_id']} ({b['branch_name']}): All items in stock" for b in full_matches]
            output.append("Branches with ALL items in stock:\n" + "\n".join(lines))
        else:
            output.append("No single branch has every item in stock.")

        if partial_matches:
            lines = [
                f"- Branch {b['branch_id']} ({b['branch_name']}): Missing {', '.join(b['missing'])}"
                for b in partial_matches
            ]
            output.append("\nBranches with partial stock:\n" + "\n".join(lines))

        return "\n".join(output)

    except httpx.ConnectError:
        return "Error: Backoffice stock service is currently unavailable."
    except httpx.TimeoutException:
        return "Error: Request to the Backoffice stock service timed out."
    except httpx.HTTPStatusError as e:
        return f"Error: Backoffice service returned HTTP {e.response.status_code}."


if __name__ == "__main__":
    # Runs the MCP server over HTTP/SSE at http://0.0.0
    mcp.run(transport="streamable-http", host="0.0.0.0", port=MCP_PORT)