
import asyncio

from mcp import ClientSession
from mcp.client.streamable_http import streamable_http_client

#from app.settings import settings


async def main():

    print("Connecting to MCP server...")

    async with streamable_http_client(
        "http://localhost:8001/mcp"
    ) as (read_stream, write_stream):

        async with ClientSession(
            read_stream,
            write_stream
        ) as session:

            await session.initialize()

            print("MCP connection successful!")

            tools = await session.list_tools()

            print("Available MCP tools:")

            for tool in tools.tools:
                print("-", tool.name)


if __name__ == "__main__":
    asyncio.run(main())
