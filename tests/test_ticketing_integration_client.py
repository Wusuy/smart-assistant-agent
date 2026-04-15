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

    def fake_get(url: str, params=None, timeout=None):
        if url.endswith("/api/scenic/list"):
            return _FakeResponse({"code": 200, "message": "success", "data": [{"id": 1, "scenicName": "West Lake Scenic Area"}]})
        raise AssertionError(f"unexpected url: {url}")

    monkeypatch.setattr("app.integrations.ticketing.client.httpx.get", fake_get)

    result = client.list_scenics()

    assert result[0]["id"] == 1


def test_list_tickets_success(monkeypatch: pytest.MonkeyPatch):
    client = TicketingClient()

    def fake_get(url: str, params=None, timeout=None):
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

    def fake_get(url: str, params=None, timeout=None):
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
        lambda _url, params=None, timeout=None: _FakeResponse({"code": 404, "message": "not found", "data": None}),
    )

    with pytest.raises(TicketingIntegrationError, match="not found"):
        client.list_scenics()

