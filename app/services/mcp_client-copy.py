"""Official MCP Python SDK client boundary; business logic remains on the MCP server."""
import asyncio,json
from app.settings import settings
from mcp import ClientSession
from mcp.client.streamable_http import streamable_http_client
from typing import Any
from mcp import Client


#def _call_tool(name: str, arguments: dict) -> dict:
    #try:
        
        # async def run():
        #     async with streamable_http_client(settings.mcp_server_url) as (read_stream, write_stream, _):
        #         async with ClientSession(read_stream, write_stream) as session:
        #             await session.initialize()
        #             result=await session.call_tool(name, arguments)
        #             structured=getattr(result, "structuredContent", None) or getattr(result, "structured_content", None)
        #             if structured:
        #                 return structured
        #             texts=[c.text for c in result.content if getattr(c, "type", None)=="text"]
        #             return json.loads(texts[0]) if texts else {"message":str(result)}
        # return asyncio.run(run())



    
def _call_tool(tool: str, arguments: dict) -> dict:
    try:
        async def run():
            async with Client(settings.mcp_server_url) as client:
                result = await client.call_tool(tool, arguments)
            if getattr(result, "is_error", False) or getattr(result, "isError", False):
                raise RuntimeError(f"MCP tool {tool} failed: {_text(result)}")
            structured = getattr(result, "structured_content", None) or getattr(result, "structuredContent", None)
            if structured is not None:
                return structured.get("result", structured) if set(structured) == {"result"} else structured
            return json.loads(_text(result))
        return asyncio.run(run())
    except Exception as exc:
        return {"found":False, "message":f"MCP service unavailable: {exc.__class__.__name__}. Start the MCP server and retry."}

def _text(result: Any) -> str:
    return "".join(getattr(c, "text", "") for c in result.content)


def order_lookup(order_id: str, customer_id: str) -> dict:
    return _call_tool("lookup_order", {"order_id":order_id, "customer_id":customer_id})

def issue_refund(order_id: str, customer_id: str, amount: float) -> dict:
    return _call_tool("issue_refund", {"order_id":order_id, "customer_id":customer_id, "amount":amount})
