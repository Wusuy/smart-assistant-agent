"""本文件用于验证订单状态查询工具行为。"""

import pytest
import importlib

from app.tools.implementations.query_order_status import query_order_status
from app.tools.schemas import QueryOrderStatusInput


def test_query_order_status_tool_success(monkeypatch: pytest.MonkeyPatch):
    module = importlib.import_module("app.tools.implementations.query_order_status")
    monkeypatch.setattr(
        module.ticketing_client,
        "get_order_status",
        lambda order_no, auth_token: {
            "orderNo": order_no,
            "status": "PROCESSING",
            "scenicName": "West Lake Scenic Area",
        },
    )

    result = query_order_status(
        QueryOrderStatusInput(
            trace_id="t-order-tool-1",
            order_no="ORD202604150001",
            auth_token="token-abc",
        )
    )

    assert result.success is True
    assert result.data["status"] == "PROCESSING"


def test_query_order_status_tool_auth_required():
    result = query_order_status(
        QueryOrderStatusInput.model_construct(
            trace_id="t-order-tool-2",
            order_no="ORD202604150001",
            auth_token="",
        )
    )

    assert result.success is False
    assert result.error_code == "AUTH_REQUIRED"


def test_query_order_status_tool_order_no_required():
    result = query_order_status(
        QueryOrderStatusInput.model_construct(
            trace_id="t-order-tool-3",
            order_no="",
            auth_token="token-abc",
        )
    )

    assert result.success is False
    assert result.error_code == "ORDER_NO_REQUIRED"


def test_query_order_status_tool_order_not_found(monkeypatch: pytest.MonkeyPatch):
    from app.integrations.ticketing.client import TicketingIntegrationError
    module = importlib.import_module("app.tools.implementations.query_order_status")

    def fake_get_order_status(order_no: str, auth_token: str):
        raise TicketingIntegrationError("INTEGRATION_404", "not found")

    monkeypatch.setattr(module.ticketing_client, "get_order_status", fake_get_order_status)

    result = query_order_status(
        QueryOrderStatusInput(
            trace_id="t-order-tool-4",
            order_no="ORD202604150404",
            auth_token="token-abc",
        )
    )

    assert result.success is False
    assert result.error_code == "ORDER_NOT_FOUND"



