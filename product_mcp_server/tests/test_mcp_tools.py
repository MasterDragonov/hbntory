import os
import pytest
from mcp import ClientSession
from mcp.client.streamable_http import streamable_http_client

MCP_URL = os.getenv("MCP_SERVER_URL", "http://localhost:8001/mcp")


async def call_mcp_tool(tool_name: str, arguments: dict) -> str:
    """Helper to connect to the live MCP server, invoke a tool, and return its text response."""
    async with streamable_http_client(MCP_URL) as (read_stream, write_stream):
        async with ClientSession(read_stream, write_stream) as session:
            await session.initialize()
            result = await session.call_tool(tool_name, arguments)
            return result.content[0].text


async def test_registered_tools():
    """Verify all 5 expected tools are exposed by the MCP server."""
    async with streamable_http_client(MCP_URL) as (read_stream, write_stream):
        async with ClientSession(read_stream, write_stream) as session:
            await session.initialize()
            tools = await session.list_tools()
            tool_names = {t.name for t in tools.tools}

    expected = {
        "list_products",
        "get_product_details",
        "check_product_stock",
        "get_branch_stock",
        "check_shopping_list",
    }
    assert expected.issubset(tool_names)


async def test_list_products_limit_and_search():
    """Verify list_products respects limit and keyword search queries."""
    text = await call_mcp_tool("list_products", {"limit": 3})
    assert "Showing 3 of" in text
    assert "SKU:" in text

    search_text = await call_mcp_tool("list_products", {"query": "Laptop", "limit": 5})
    assert "HB-LAP-1001" in search_text


async def test_get_product_details_valid_and_404():
    """Verify valid SKU lookup returns full metadata and unknown SKU returns a clean error."""
    valid_text = await call_mcp_tool("get_product_details", {"identifier": "HB-LAP-1001"})
    assert "SKU: HB-LAP-1001" in valid_text
    assert "Holberton Student Laptop 14" in valid_text
    assert "$799.0" in valid_text

    missing_text = await call_mcp_tool("get_product_details", {"identifier": "INVALID-999"})
    assert "Error:" in missing_text
    assert "not found" in missing_text.lower()


async def test_check_product_stock_seeded_and_normalization():
    """Verify product stock lookup across branches and case/whitespace normalization."""
    # HB-MON-2101 is seeded in both Richmond (4) and Melbourne CBD (7)
    text = await call_mcp_tool("check_product_stock", {"sku": " hb-mon-2101 "})
    assert "Richmond" in text
    assert "4 units" in text
    assert "Melbourne CBD" in text
    assert "7 units" in text


async def test_check_product_stock_zero_quantity_and_unknown():
    """Verify zero-quantity stock rows (HB-MON-2102) and unknown SKUs behave cleanly."""
    zero_text = await call_mcp_tool("check_product_stock", {"sku": "HB-MON-2102"})
    assert "St Kilda" in zero_text
    assert "0 units" in zero_text

    unknown_text = await call_mcp_tool("check_product_stock", {"sku": "HB-FAKE-0000"})
    assert "No stock records found" in unknown_text


async def test_get_branch_stock_valid_and_invalid():
    """Verify branch stock listing for Melbourne CBD (ID 1) and invalid branch ID handling."""
    branch_text = await call_mcp_tool("get_branch_stock", {"branch_id": 1})
    assert "Melbourne CBD" in branch_text
    assert "HB-MON-2101: 7 units" in branch_text
    assert "HB-SWT-6201: 3 units" in branch_text

    invalid_branch = await call_mcp_tool("get_branch_stock", {"branch_id": 999})
    assert "Error:" in invalid_branch
    assert "not found" in invalid_branch.lower()


async def test_check_shopping_list_full_and_partial_matches():
    """Verify shopping list identifies Richmond as a full match and Melbourne CBD as partial."""
    text = await call_mcp_tool(
        "check_shopping_list",
        {"skus": ["HB-LAP-1001", "HB-MON-2101"]},
    )
    assert "Branches with ALL items in stock:" in text
    assert "Richmond" in text
    assert "Branches with partial stock:" in text
    assert "Melbourne CBD" in text
    assert "Missing HB-LAP-1001" in text


async def test_check_shopping_list_excludes_zero_stock_and_empty_input():
    """Verify items with 0 quantity (HB-MON-2102) are not counted as in stock."""
    zero_list = await call_mcp_tool("check_shopping_list", {"skus": ["HB-MON-2102"]})
    assert "None of the requested items are currently in stock" in zero_list

    empty_list = await call_mcp_tool("check_shopping_list", {"skus": []})
    assert "Error:" in empty_list

