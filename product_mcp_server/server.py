import os
import httpx
from dotenv import load_dotenv
from mcp.server.mcpserver import MCPServer

load_dotenv()

MCP_PORT = int(os.getenv("MCP_PORT", 8001))
PRODUCT_API_URL = os.getenv("PRODUCT_API_URL", "http://localhost:8000").rstrip("/")
BACKOFFICE_API_URL = os.getenv("BACKOFFICE_API_URL", "https://localhost:8002").rstrip("/")

# Initialize FastMCP on 0.0.0.0 so Docker containers can reach it
mcp = MCPServer("ProductCatalogServer")


@mcp.tool()
async def list_products() -> str:
    """List all available products from the external catalog with their IDs, names, and prices."""
    url = f"{PRODUCT_API_URL}/products"
    try:
        async with httpx.AsyncClient(timeout=5.0) as client:
            response = await client.get(url)
            response.raise_for_status()
            products = response.json()

        if not products:
            return "No products are currently available in the catalog."

        lines = []
        for p in products:
            p_id = p.get("id", "N/A")
            name = p.get("name", "Unknown")
            price = p.get("price", "N/A")
            lines.append(f"- ID: {p_id} | Name: {name} | Price: ${price}")

        return "\n".join(lines)

    except httpx.ConnectError:
        return "Error: Product catalog service is currently unavailable. Please try again later."
    except httpx.TimeoutException:
        return "Error: Request to the product catalog service timed out."
    except httpx.HTTPStatusError as e:
        return f"Error: Product catalog returned HTTP {e.response.status_code}."
    except Exception as e:
        return f"Error: Unexpected failure retrieving products ({str(e)})."


@mcp.tool()
async def get_product_details(product_id: str) -> str:
    """Retrieve full details (name, description, category, price) for a single product by its ID."""
    url = f"{PRODUCT_API_URL}/products/{product_id}"
    try:
        async with httpx.AsyncClient(timeout=5.0) as client:
            response = await client.get(url)

            if response.status_code == 404:
                return f"Error: Product with ID '{product_id}' was not found."

            response.raise_for_status()
            p = response.json()

        return (
            f"Product ID: {p.get('id', product_id)}\n"
            f"Name: {p.get('name', 'Unknown')}\n"
            f"Category: {p.get('category', 'N/A')}\n"
            f"Price: ${p.get('price', 'N/A')}\n"
            f"Description: {p.get('description', 'No description available.')}"
        )

    except httpx.ConnectError:
        return "Error: Product catalog service is currently unavailable. Please try again later."
    except httpx.TimeoutException:
        return "Error: Request to the product catalog service timed out."
    except httpx.HTTPStatusError as e:
        return f"Error: Product catalog returned HTTP {e.response.status_code}."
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


if __name__ == "__main__":
    # Runs the MCP server over HTTP/SSE at http://0.0.0
    mcp.run(transport="streamable-http", host="0.0.0.0", port=MCP_PORT)