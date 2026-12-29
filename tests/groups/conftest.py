from unittest.mock import Mock

import pytest

from monarch_mcp.server import create_mcp


@pytest.fixture
def call_tool(tmp_path, monkeypatch):
    session = tmp_path / "session.json"
    session.write_text('{"token":"offline-test"}', encoding="utf-8")
    monkeypatch.setattr(
        "httpx.HTTPTransport.handle_request",
        Mock(side_effect=AssertionError("Unexpected HTTP request")),
    )
    manager = create_mcp()._tool_manager

    async def call(tool_name, **arguments):
        return await manager.call_tool(
            tool_name,
            {"session_path": str(session), **arguments},
            convert_result=False,
        )

    return call
