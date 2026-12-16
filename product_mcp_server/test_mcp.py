import asyncio
from mcp import ClientSession
from mcp.client.streamable_http import streamable_http_client

async def main():
    url = "http://localhost:8001/mcp"
    async with streamable_http_client(url) as (read_stream, write_stream):
        async with ClientSession(read_stream, write_stream) as session:
            await session.initialize()

            # 1. Verify all 5 tools are registered
            tools = await session.list_tools()
            print("1. Registered Tools:", [t.name for t in tools.tools])

            # 2. Catalog: list_products
            print("\n2. --- Testing list_products (limit=3) ---")
            res = await session.call_tool("list_products", {"limit": 3})
            print(res.content[0].text)

            # 3. Catalog: get_product_details (Valid SKU)
            print("\n3. --- Testing get_product_details (Valid: HB-LAP-1001) ---")
            res = await session.call_tool("get_product_details", {"identifier": "HB-LAP-1001"})
            print(res.content[0].text)

            # 4. Catalog: get_product_details (404 Invalid ID)
            print("\n4. --- Testing get_product_details (404: INVALID-999) ---")
            res = await session.call_tool("get_product_details", {"identifier": "INVALID-999"})
            print(res.content[0].text)

            # 5. Stock (SQL): check_product_stock
            print("\n5. --- Testing check_product_stock (sku='HB-LAP-1001') ---")
            res = await session.call_tool("check_product_stock", {"sku": "HB-LAP-1001"})
            print(res.content[0].text)

            # 6. Stock (SQL): get_branch_stock (Valid Branch 1)
            print("\n6. --- Testing get_branch_stock (branch_id=1) ---")
            res = await session.call_tool("get_branch_stock", {"branch_id": 1})
            print(res.content[0].text)

            # 7. Stock (SQL): get_branch_stock (Non-existent Branch 999)
            print("\n7. --- Testing get_branch_stock (branch_id=999) ---")
            res = await session.call_tool("get_branch_stock", {"branch_id": 999})
            print(res.content[0].text)

            # 8. Stock (SQL): check_shopping_list
            print("\n8. --- Testing check_shopping_list ---")
            res = await session.call_tool(
                "check_shopping_list",
                {"skus": ["HB-LAP-1001", "HB-MON-2101"]}
            )
            print(res.content[0].text)

if __name__ == "__main__":
    asyncio.run(main())
