"""本文件用于验证查询所有订单工具行为。"""

import pytest
import importlib

from app.tools.implementations.query_all_orders import query_all_orders
from app.tools.schemas import QueryAllOrdersInput


def test_query_all_orders_tool_success_with_empty_orders(monkeypatch: pytest.MonkeyPatch):
    """测试查询所有订单工具在成功时返回空订单列表"""
    module = importlib.import_module("app.tools.implementations.query_all_orders")
    monkeypatch.setattr(
        module.ticketing_client,
        "get_all_orders",
        lambda auth_token: [],
    )

    result = query_all_orders(
        QueryAllOrdersInput(
            trace_id="t-all-orders-tool-1",
            auth_token="token-abc",
        )
    )

    assert result.success is True
    assert result.data == {"orders": []}
    assert result.message == "success"


def test_query_all_orders_tool_success_with_orders(monkeypatch: pytest.MonkeyPatch):
    """测试查询所有订单工具在成功时返回订单列表"""
    module = importlib.import_module("app.tools.implementations.query_all_orders")
    monkeypatch.setattr(
        module.ticketing_client,
        "get_all_orders",
        lambda auth_token: [
            {"orderNo": "ORD001", "status": "PAID"},
            {"orderNo": "ORD002", "status": "PROCESSING"},
        ],
    )

    result = query_all_orders(
        QueryAllOrdersInput(
            trace_id="t-all-orders-tool-2",
            auth_token="token-abc",
        )
    )

    assert result.success is True
    assert len(result.data["orders"]) == 2
    assert result.data["orders"][0]["orderNo"] == "ORD001"
    assert result.message == "success"


def test_query_all_orders_tool_auth_required():
    """测试查询所有订单工具在未登录时返回 AUTH_REQUIRED"""
    result = query_all_orders(
        QueryAllOrdersInput.model_construct(
            trace_id="t-all-orders-tool-3",
            auth_token="",
        )
    )

    assert result.success is False
    assert result.error_code == "AUTH_REQUIRED"
    assert result.message == "请先登录后再查询订单列表。"


def test_query_all_orders_tool_integration_error(monkeypatch: pytest.MonkeyPatch):
    """测试查询所有订单工具在集成错误时正确处理"""
    from app.integrations.ticketing.client import TicketingIntegrationError
    module = importlib.import_module("app.tools.implementations.query_all_orders")

    def fake_get_all_orders(auth_token: str):
        raise TicketingIntegrationError("INTEGRATION_500", "Order not found or still processing")

    monkeypatch.setattr(module.ticketing_client, "get_all_orders", fake_get_all_orders)

    result = query_all_orders(
        QueryAllOrdersInput(
            trace_id="t-all-orders-tool-4",
            auth_token="token-abc",
        )
    )

    assert result.success is False
    assert result.error_code == "INTEGRATION_500"
    assert result.message == "Order not found or still processing"


def test_query_all_orders_tool_auth_error_from_integration(monkeypatch: pytest.MonkeyPatch):
    """测试查询所有订单工具在集成层返回 AUTH_REQUIRED 时正确处理"""
    from app.integrations.ticketing.client import TicketingIntegrationError
    module = importlib.import_module("app.tools.implementations.query_all_orders")

    def fake_get_all_orders(auth_token: str):
        raise TicketingIntegrationError("AUTH_REQUIRED", "请先登录后再查询订单列表。")

    monkeypatch.setattr(module.ticketing_client, "get_all_orders", fake_get_all_orders)

    result = query_all_orders(
        QueryAllOrdersInput(
            trace_id="t-all-orders-tool-5",
            auth_token="token-abc",
        )
    )

    assert result.success is False
    assert result.error_code == "AUTH_REQUIRED"
    assert result.message == "请先登录后再查询订单列表。"