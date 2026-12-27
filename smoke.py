import asyncio
import os
from mcp import ClientSession
from mcp.client.streamable_http import streamablehttp_client

async def test():
    token = os.getenv("FTDI_MCP_TOKEN")
    headers = {"Authorization":"Bearer " + token} if token else {}
    async with streamablehttp_client("http://127.0.0.1:8765/mcp", headers=headers) as (r,w,_):
        async with ClientSession(r,w) as client:
            await client.initialize()
            print([t.name for t in (await client.list_tools()).tools])
            state = (await client.call_tool("gpio_read", {})).structuredContent
            print(state)
            if state["mode"] != "mock":
                raise RuntimeError("Mock only")
            for level in (1,0):
                result = await client.call_tool("gpio_write", {"pin":"TXD","level":level})
                assert not result.isError
                assert (await client.call_tool("gpio_read", {})).structuredContent["levels"]["TXD"] == level
            assert (await client.call_tool("gpio_write", {"pin":"RXD","level":1})).isError
            print("PASS")

os.environ["no_proxy"] = os.environ["NO_PROXY"] = "*"
asyncio.run(test())
