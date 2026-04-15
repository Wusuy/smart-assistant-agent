"""本文件用于验证库存查询工具的主链路与错误语义。"""

import pytest

from app.tools.implementations.query_inventory import query_ticket_inventory
from app.tools.schemas import QueryTicketInventoryInput


def test_query_inventory_tool_success_with_non_standard_scenic_name(monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setattr(
        "app.tools.implementations.query_inventory.ticketing_client.list_scenics",
        lambda: [{"id": 1, "scenicName": "West Lake Scenic Area"}],
    )
    monkeypatch.setattr(
        "app.tools.implementations.query_inventory.ticketing_client.list_tickets",
        lambda scenic_id: [
            {
                "id": 11,
                "ticketName": "West Lake Adult",
                "ticketType": "adult",
                "visitDate": "2026-04-15",
            }
        ]
        if scenic_id == "1"
        else [],
    )
    monkeypatch.setattr(
        "app.tools.implementations.query_inventory.ticketing_client.get_stock",
        lambda ticket_id: {"ticketId": int(ticket_id), "stock": 66},
    )

    result = query_ticket_inventory(
        QueryTicketInventoryInput(
            trace_id="t-1",
            scenic_name="西湖",
            date="2026-04-15",
            ticket_type=None,
            time_range=None,
        )
    )

    assert result.success is True
    assert result.data["scenic_name"] == "West Lake Scenic Area"
    assert result.data["total_stock"] == 66


def test_query_inventory_tool_returns_not_matched_error(monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setattr(
        "app.tools.implementations.query_inventory.ticketing_client.list_scenics",
        lambda: [{"id": 1, "scenicName": "Yellow Mountain Scenic Area"}],
    )

    result = query_ticket_inventory(
        QueryTicketInventoryInput(
            trace_id="t-2",
            scenic_name="西湖",
            date="2026-04-15",
            ticket_type=None,
            time_range=None,
        )
    )

    assert result.success is False
    assert result.error_code == "SCENIC_NOT_MATCHED"


def test_query_inventory_tool_returns_ambiguous_error(monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setattr(
        "app.tools.implementations.query_inventory.ticketing_client.list_scenics",
        lambda: [
            {"id": 1, "scenicName": "West Lake Scenic Area"},
            {"id": 2, "scenicName": "West Lake Park"},
        ],
    )

    result = query_ticket_inventory(
        QueryTicketInventoryInput(
            trace_id="t-3",
            scenic_name="west lake",
            date="2026-04-15",
            ticket_type=None,
            time_range=None,
        )
    )

    assert result.success is False
    assert result.error_code == "SCENIC_MATCH_AMBIGUOUS"