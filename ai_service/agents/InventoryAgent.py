import os

from google.adk.agents import Agent
from google.adk.models.lite_llm import LiteLlm
from google.adk.tools.mcp_tool import McpToolset
from google.adk.tools.mcp_tool.mcp_session_manager import StreamableHTTPConnectionParams


MCP_URL = os.getenv("MCP_SERVER_URL", "http://localhost:8001/mcp")

inventory_agent = Agent(
    name="inventory_agent",
    model=LiteLlm(model="ollama_chat/llama3.2:1b"),
    instruction="""You are an inventory agent. Only print the results gathered from the MCP, no extra information.
    Use the connected MCP tools to answer questions about products and stock.
    
    Your only goal is to answer customer questions about
    products and store inventory using your connected MCP tools
    
    You must be able to answer questions about:
    - Stock of a product across branches
    - Stock available in one branch
    - Whether a shopping list can be satisfied by one or more branches

    Rules:
    - Only answer questions related to products, stock, and store branches. Politely decline unrelated questions.
    - Always use your MCP tools to check data before answering.
    - Do not invent or guess product names, product details, stock quantities or branch availability
    - Please keep your answer short, simple, and accurate.
    - If a tool returns an error or empty result, explain briefly what could not be retrieved.
    """,

    tools=[
        McpToolset(
            connection_params=StreamableHTTPConnectionParams(url=MCP_URL),
            tool_filter=["list_products", "get_product_details"]
        )
    ],
)

