"""本文件用于验证 Tool Gateway 最小行为。"""

import pytest

from app.tools.gateway import tool_gateway
from app.tools.registry import TOOL_REGISTRY
from app.tools.schemas import ToolResult


def test_gateway_rejects_invalid_tool_name():
    with pytest.raises(ValueError, match="TOOL_NOT_FOUND"):
        tool_gateway.call("invalid_tool", {})


def test_gateway_rejects_missing_required_arguments():
    with pytest.raises(ValueError, match="TOOL_INPUT_INVALID"):
        tool_gateway.call("query_ticket_inventory", {"scenic_name": "西湖"})


def test_gateway_dispatches_valid_tool(monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setitem(TOOL_REGISTRY, "query_ticket_inventory", lambda _input: ToolResult(success=True, data={"total_stock": 20}, message="success"))

    result = tool_gateway.call(
        "query_ticket_inventory",
        {
            "scenic_name": "西湖",
            "date": "2026-04-15",
            "ticket_type": None,
            "time_range": None,
        },
    )

    assert result.success is True
    assert result.data["total_stock"] == 20


