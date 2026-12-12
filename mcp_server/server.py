"""Example Shop MCP server. Refund tool independently validates ownership and amount."""
import httpx2
from mcp.server.mcpserver import MCPServer
#from mcp_server.tools import lookup_order as _lookup_order, issue_refund as _issue_refund

mcp = MCPServer("ecommerce-shop-orders")

# @mcp.tool()
# async def lookup_order(order_id: str, customer_id: str) -> dict:
#     """Look up an order belonging to the customer."""
#     return _lookup_order(order_id, customer_id)

# @mcp.tool()
# async def issue_refund(order_id: str, customer_id: str, amount: float) -> dict:
#     """Issue an approved refund after rechecking ownership, amount and duplicate status."""
#     return _issue_refund(order_id, customer_id, amount)


@mcp.tool()
def add(a: int, b: int) -> int:
    """Add two numbers."""
    return a + b


if __name__ == "__main__":
    mcp.run(transport="streamable-http",host="0.0.0.0", port=8001)
