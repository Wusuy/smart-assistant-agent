"""本文件用于验证 QueryAgentService 的统一主流程行为。"""

import pytest

from app.agents.query_agent.service import query_agent_service
from app.agents.shared.models import AgentRequest
from app.capabilities.llm import llm_client
from app.tools.schemas import ToolResult


def _build_request(message: str = "西湖明天有票吗？", auth_token: str | None = None) -> AgentRequest:
    return AgentRequest(
        trace_id="t-query-service",
        session_id="s-query-service",
        user_id="u1",
        user_message=message,
        auth_token=auth_token,
        state={},
        history=[],
    )


def test_service_uses_inventory_spec_and_tool(monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setattr(
        llm_client,
        "invoke_json",
        lambda **_kwargs: {
            "query_kind": "inventory_query",
            "scenic_name": "西湖",
            "date": "2026-04-16",
            "ticket_type": None,
            "time_range": None,
        },
    )

    captured: dict[str, str] = {}

    def fake_call(tool_name: str, arguments: dict) -> ToolResult:
        captured["tool_name"] = tool_name
        assert arguments["scenic_name"] == "西湖"
        return ToolResult(
            success=True,
            data={
                "scenic_name": "West Lake Scenic Area",
                "date": "2026-04-16",
                "items": [{"ticket_name": "West Lake Adult", "stock": 30}],
                "total_stock": 30,
                "has_available": True,
            },
            message="success",
        )

    monkeypatch.setattr("app.agents.query_agent.service.tool_gateway.call", fake_call)

    result = query_agent_service.handle(_build_request())

    assert captured["tool_name"] == "query_ticket_inventory"
    assert result.agent_name == "query"
    assert result.facts["query_kind"] == "inventory_query"
    assert result.facts["tool_name"] == "query_ticket_inventory"


def test_service_returns_spec_failure_when_tool_fails(monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setattr(
        llm_client,
        "invoke_json",
        lambda **_kwargs: {
            "query_kind": "inventory_query",
            "scenic_name": "西湖",
            "date": "2026-04-16",
            "ticket_type": None,
            "time_range": None,
        },
    )

    monkeypatch.setattr(
        "app.agents.query_agent.service.tool_gateway.call",
        lambda tool_name, arguments: ToolResult(
            success=False,
            data={},
            message="未能匹配到对应景区",
            error_code="SCENIC_NOT_MATCHED",
        ),
    )

    result = query_agent_service.handle(_build_request())

    assert result.agent_name == "query"
    assert result.facts["error_code"] == "SCENIC_NOT_MATCHED"
    assert "库存查询失败" in result.reply_draft


def test_service_returns_clear_error_for_unsupported_query_kind(monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setattr(
        llm_client,
        "invoke_json",
        lambda **_kwargs: {
            "query_kind": "weather_query",
            "scenic_name": None,
            "date": None,
            "ticket_type": None,
            "time_range": None,
            "order_no": None,
        },
    )

    result = query_agent_service.handle(_build_request("帮我查订单状态"))

    assert result.agent_name == "query"
    assert result.facts["error_code"] == "UNSUPPORTED_QUERY_KIND"


def test_service_uses_order_status_spec_and_tool(monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setattr(
        llm_client,
        "invoke_json",
        lambda **_kwargs: {
            "query_kind": "order_status_query",
            "order_no": "ORD202604150001",
            "scenic_name": None,
            "date": None,
            "ticket_type": None,
            "time_range": None,
        },
    )

    captured: dict[str, str] = {}

    def fake_call(tool_name: str, arguments: dict) -> ToolResult:
        captured["tool_name"] = tool_name
        assert arguments["order_no"] == "ORD202604150001"
        assert arguments["auth_token"] == "token-abc"
        return ToolResult(
            success=True,
            data={
                "orderNo": "ORD202604150001",
                "status": "PROCESSING",
                "scenicName": "West Lake Scenic Area",
                "visitDate": "2026-04-16",
            },
            message="success",
        )

    monkeypatch.setattr("app.agents.query_agent.service.tool_gateway.call", fake_call)

    result = query_agent_service.handle(_build_request("帮我查订单状态", auth_token="token-abc"))

    assert captured["tool_name"] == "query_order_status"
    assert result.task_stage == "completed"
    assert result.facts["query_kind"] == "order_status_query"
    assert result.facts["tool_name"] == "query_order_status"


def test_service_order_status_auth_required(monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setattr(
        llm_client,
        "invoke_json",
        lambda **_kwargs: {
            "query_kind": "order_status_query",
            "order_no": "ORD202604150001",
            "scenic_name": None,
            "date": None,
            "ticket_type": None,
            "time_range": None,
        },
    )

    result = query_agent_service.handle(_build_request("帮我查订单状态"))

    assert result.agent_name == "query"
    assert result.facts["error_code"] == "AUTH_REQUIRED"
    assert "请先登录" in result.reply_draft


def test_service_order_list_query_with_empty_orders(monkeypatch: pytest.MonkeyPatch):
    """测试订单列表查询在订单为空时返回正确回复"""
    monkeypatch.setattr(
        llm_client,
        "invoke_json",
        lambda **_kwargs: {
            "query_kind": "order_list_query",
            "scenic_name": None,
            "date": None,
            "ticket_type": None,
            "time_range": None,
            "order_no": None,
        },
    )

    monkeypatch.setattr(
        "app.agents.query_agent.service.tool_gateway.call",
        lambda tool_name, arguments: ToolResult(
            success=True,
            data={"orders": []},
            message="success",
        ),
    )

    result = query_agent_service.handle(_build_request("查询一下我所有的订单", auth_token="token-abc"))

    assert result.agent_name == "query"
    assert result.task_stage == "completed"
    assert result.facts["query_kind"] == "order_list_query"
    assert result.facts["tool_name"] == "query_all_orders"
    assert result.reply_draft == "您当前没有订单。"


def test_service_order_list_query_with_orders(monkeypatch: pytest.MonkeyPatch):
    """测试订单列表查询在有订单时返回正确回复"""
    monkeypatch.setattr(
        llm_client,
        "invoke_json",
        lambda **_kwargs: {
            "query_kind": "order_list_query",
            "scenic_name": None,
            "date": None,
            "ticket_type": None,
            "time_range": None,
            "order_no": None,
        },
    )

    monkeypatch.setattr(
        "app.agents.query_agent.service.tool_gateway.call",
        lambda tool_name, arguments: ToolResult(
            success=True,
            data={
                "orders": [
                    {"orderNo": "ORD001", "status": "PAID", "scenicName": "西湖"},
                    {"orderNo": "ORD002", "status": "PROCESSING", "scenicName": "黄山"},
                ],
            },
            message="success",
        ),
    )

    result = query_agent_service.handle(_build_request("查询一下我所有的订单", auth_token="token-abc"))

    assert result.agent_name == "query"
    assert result.task_stage == "completed"
    assert result.facts["query_kind"] == "order_list_query"
    assert result.facts["tool_name"] == "query_all_orders"
    assert "您当前共有 2 个订单" in result.reply_draft
    assert "ORD001" in result.reply_draft
    assert "ORD002" in result.reply_draft