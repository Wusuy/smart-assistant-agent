"""本文件用于验证票务 Integration Client 原子接口行为。"""

import pytest

from app.integrations.ticketing.client import TicketingClient, TicketingIntegrationError


class _FakeResponse:
    def __init__(self, body: dict, status_code: int = 200):
        self._body = body
        self.status_code = status_code

    def raise_for_status(self) -> None:
        if self.status_code >= 400:
            raise RuntimeError("http status error")

    def json(self) -> dict:
        return self._body


def test_list_scenics_success(monkeypatch: pytest.MonkeyPatch):
    client = TicketingClient()

    def fake_get(url: str, params=None, headers=None, timeout=None):
        if url.endswith("/api/scenic/list"):
            return _FakeResponse({"code": 200, "message": "success", "data": [{"id": 1, "scenicName": "West Lake Scenic Area"}]})
        raise AssertionError(f"unexpected url: {url}")

    monkeypatch.setattr("app.integrations.ticketing.client.httpx.get", fake_get)

    result = client.list_scenics()

    assert result[0]["id"] == 1


def test_list_tickets_success(monkeypatch: pytest.MonkeyPatch):
    client = TicketingClient()

    def fake_get(url: str, params=None, headers=None, timeout=None):
        if url.endswith("/api/ticket/list"):
            assert params == {"scenicId": "1"}
            return _FakeResponse(
                {
                    "code": 200,
                    "message": "success",
                    "data": [{"id": 11, "ticketName": "West Lake Adult", "ticketType": "adult"}],
                }
            )
        raise AssertionError(f"unexpected url: {url}")

    monkeypatch.setattr("app.integrations.ticketing.client.httpx.get", fake_get)

    result = client.list_tickets("1")

    assert result[0]["id"] == 11


def test_get_stock_success(monkeypatch: pytest.MonkeyPatch):
    client = TicketingClient()

    def fake_get(url: str, params=None, headers=None, timeout=None):
        if url.endswith("/api/stock/11"):
            return _FakeResponse({"code": 200, "message": "success", "data": {"ticketId": 11, "stock": 66}})
        raise AssertionError(f"unexpected url: {url}")

    monkeypatch.setattr("app.integrations.ticketing.client.httpx.get", fake_get)

    result = client.get_stock("11")

    assert result["stock"] == 66


def test_non_200_business_code_raises_error(monkeypatch: pytest.MonkeyPatch):
    client = TicketingClient()

    monkeypatch.setattr(
        "app.integrations.ticketing.client.httpx.get",
        lambda _url, params=None, headers=None, timeout=None: _FakeResponse({"code": 404, "message": "not found", "data": None}),
    )

    with pytest.raises(TicketingIntegrationError, match="not found"):
        client.list_scenics()


def test_get_order_status_passes_bearer_header(monkeypatch: pytest.MonkeyPatch):
    client = TicketingClient()

    def fake_get(url: str, params=None, headers=None, timeout=None):
        if url.endswith("/api/order/ORD202604150001"):
            assert headers == {"Authorization": "Bearer token-abc"}
            return _FakeResponse(
                {
                    "code": 200,
                    "message": "success",
                    "data": {
                        "orderNo": "ORD202604150001",
                        "status": "PROCESSING",
                    },
                }
            )
        raise AssertionError(f"unexpected url: {url}")

    monkeypatch.setattr("app.integrations.ticketing.client.httpx.get", fake_get)

    result = client.get_order_status("ORD202604150001", "token-abc")

    assert result["status"] == "PROCESSING"


def test_get_order_status_requires_token():
    client = TicketingClient()

    with pytest.raises(TicketingIntegrationError, match="请先登录"):
        client.get_order_status("ORD202604150001", "")


def test_code_1_treated_as_success(monkeypatch: pytest.MonkeyPatch):
    """测试 code=1 时视为成功（适配当前票务后端协议）"""
    client = TicketingClient()

    monkeypatch.setattr(
        "app.integrations.ticketing.client.httpx.get",
        lambda _url, params=None, headers=None, timeout=None: _FakeResponse({"code": 1, "msg": "success", "data": []}),
    )

    result = client.list_scenics()
    assert result == []


def test_code_200_still_success_for_compatibility(monkeypatch: pytest.MonkeyPatch):
    """测试 code=200 时仍视为成功（兼容性）"""
    client = TicketingClient()

    monkeypatch.setattr(
        "app.integrations.ticketing.client.httpx.get",
        lambda _url, params=None, headers=None, timeout=None: _FakeResponse({"code": 200, "message": "success", "data": []}),
    )

    result = client.list_scenics()
    assert result == []


def test_business_error_code_raises_with_msg_field(monkeypatch: pytest.MonkeyPatch):
    """测试业务失败码时抛出异常，并正确提取 msg 字段"""
    client = TicketingClient()

    monkeypatch.setattr(
        "app.integrations.ticketing.client.httpx.get",
        lambda _url, params=None, headers=None, timeout=None: _FakeResponse(
            {"code": 500, "msg": "Order not found or still processing"}
        ),
    )

    with pytest.raises(TicketingIntegrationError) as exc_info:
        client.list_scenics()

    assert exc_info.value.code == "INTEGRATION_500"
    assert exc_info.value.message == "Order not found or still processing"


def test_get_all_orders_success_with_empty_list(monkeypatch: pytest.MonkeyPatch):
    """测试 get_all_orders 在成功时返回空列表"""
    client = TicketingClient()

    def fake_get(url: str, params=None, headers=None, timeout=None):
        if url.endswith("/api/order/my"):
            assert headers == {"Authorization": "Bearer token-abc"}
            return _FakeResponse({"code": 1, "msg": "success", "data": []})
        raise AssertionError(f"unexpected url: {url}")

    monkeypatch.setattr("app.integrations.ticketing.client.httpx.get", fake_get)

    result = client.get_all_orders("token-abc")
    assert result == []


def test_get_all_orders_requires_token():
    """测试 get_all_orders 在未登录时抛出异常"""
    client = TicketingClient()

    with pytest.raises(TicketingIntegrationError, match="请先登录"):
        client.get_all_orders("")


def test_get_all_orders_with_orders_data(monkeypatch: pytest.MonkeyPatch):
    """测试 get_all_orders 在有订单数据时正确返回"""
    client = TicketingClient()

    def fake_get(url: str, params=None, headers=None, timeout=None):
        if url.endswith("/api/order/my"):
            return _FakeResponse({
                "code": 1,
                "msg": "success",
                "data": [
                    {"orderNo": "ORD001", "status": "PAID"},
                    {"orderNo": "ORD002", "status": "PROCESSING"},
                ],
            })
        raise AssertionError(f"unexpected url: {url}")

    monkeypatch.setattr("app.integrations.ticketing.client.httpx.get", fake_get)

    result = client.get_all_orders("token-abc")
    assert len(result) == 2
    assert result[0]["orderNo"] == "ORD001"
    assert result[1]["orderNo"] == "ORD002"