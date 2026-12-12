
"""Synchronous client boundary for the shop MCP server."""

import asyncio
from typing import Any

#from mcp import ClientSession
#from mcp.client.streamable_http import streamable_http_client
from mcp import Client
#from app.settings import settings


# async def _call_tool_async(tool: str,arguments: dict[str, Any]) -> dict[str, Any]:
#     try:
#         async with Client("http://localhost:8001/mcp") as client:
#             #async with ClientSession(read_stream, write_stream) as session:
#                 #await session.initialize()
#                 #result = await session.call_tool(tool, arguments)
#             result=await client.call_tool(tool,arguments)
#             print(result.structured_content) 
#     except Exception as exc:
#         print(exc)
#         return {"found":False, "message":f"MCP service unavailable: {exc.__class__.__name__}. Start the MCP server and retry."}


async def main() -> None:
    async with Client("http://localhost:8000/mcp") as client:
        result = await client.call_tool("add", {"a": 1, "b": 2})
        print(result.structured_content)  # {'result': 3}


asyncio.run(main())


# def _call_tool(tool: str,arguments: dict[str, Any]) -> dict[str, Any]:
#     """Call a server tool from synchronous LangGraph nodes."""
#     return asyncio.run(_call_tool_async(tool, arguments))


# def order_lookup(order_id: str,customer_id: str) -> dict[str, Any]:
#     return _call_tool("lookup_order",{"order_id": order_id,"customer_id": customer_id})


# def issue_refund(order_id: str,customer_id: str,amount: float) -> dict[str, Any]:
#     return _call_tool("issue_refund",{"order_id": order_id,"customer_id": customer_id,"amount": amount})


#order_lookup('ORD-1001','CUST-1001')
