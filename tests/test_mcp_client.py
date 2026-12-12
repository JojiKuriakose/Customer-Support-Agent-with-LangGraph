from contextlib import asynccontextmanager
from types import SimpleNamespace

import pytest

from app.services import mcp_client


class FakeSession:
    def __init__(self, read_stream, write_stream):
        self.initialized = False

    async def __aenter__(self):
        return self

    async def __aexit__(self, exc_type, exc, traceback):
        return False

    async def initialize(self):
        self.initialized = True

    async def call_tool(self, name, arguments):
        return SimpleNamespace(
            is_error=False,
            structured_content={"found": True, "order_id": "ORD-1001"},
            content=[],
        )


def test_order_lookup_uses_streamable_http_and_returns_structured_result(monkeypatch):
    transport_args = []

    @asynccontextmanager
    async def fake_transport(url):
        transport_args.append(url)
        yield object(), object()

    monkeypatch.setattr(mcp_client, "streamable_http_client", fake_transport)
    monkeypatch.setattr(mcp_client, "ClientSession", FakeSession)
    monkeypatch.setattr(mcp_client.settings, "mcp_server_url", "http://mcp.test/mcp")

    result = mcp_client.order_lookup("ORD-1001", "CUST-1001")

    assert result == {"found": True, "order_id": "ORD-1001"}
    assert transport_args == ["http://mcp.test/mcp"]


def test_mcp_tool_errors_are_not_reported_as_missing_orders(monkeypatch):
    @asynccontextmanager
    async def fake_transport(url):
        yield object(), object()

    class FailingSession(FakeSession):
        async def call_tool(self, name, arguments):
            return SimpleNamespace(
                is_error=True,
                structured_content=None,
                content=[SimpleNamespace(text="Order lookup failed")],
            )

    monkeypatch.setattr(mcp_client, "streamable_http_client", fake_transport)
    monkeypatch.setattr(mcp_client, "ClientSession", FailingSession)

    with pytest.raises(mcp_client.MCPClientError, match="Order lookup failed"):
        mcp_client.order_lookup("ORD-1001", "CUST-1001")

