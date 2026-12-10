import asyncio
from mcp import ClientSession
from mcp.client.streamable_http import streamable_http_client

async def main():
    url = "http://localhost:8001/mcp"
    async with streamable_http_client(url) as (read_stream, write_stream):
        async with ClientSession(read_stream, write_stream) as session:
            await session.initialize()

            # 1. List available tools
            tools = await session.list_tools()
            print("Available Tools:", [t.name for t in tools.tools])

            # 2. Test list_products
            print("\n--- Testing list_products ---")
            res = await session.call_tool("list_products", {})
            print(res.content[0].text)

            # 3. Test get_product_details (Valid ID - adjust '1' to a real ID)
            print("\n--- Testing get_product_details (Valid) ---")
            res = await session.call_tool("get_product_details", {"product_id": "1"})
            print(res.content[0].text)

            # 4. Test get_product_details (404 Invalid ID)
            print("\n--- Testing get_product_details (404) ---")
            res = await session.call_tool("get_product_details", {"product_id": "999999"})
            print(res.content[0].text)

if __name__ == "__main__":
    asyncio.run(main())