"""本文件用于验证 inventory_query_spec 的差异逻辑。"""

from app.agents.query_agent.models import QueryIntent
from app.agents.query_agent.specs import inventory_query_spec
from app.agents.shared.models import AgentRequest


def _request() -> AgentRequest:
    return AgentRequest(
        trace_id="t-spec",
        session_id="s-spec",
        user_id="u1",
        user_message="西湖明天有票吗？",
        state={},
        history=[],
    )


def test_inventory_spec_build_arguments():
    intent = QueryIntent(
        query_kind="inventory_query",
        scenic_name="西湖",
        date="2026-04-16",
        ticket_type="成人票",
        time_range=None,
    )

    args = inventory_query_spec.build_arguments(_request(), intent)

    assert args["trace_id"] == "t-spec"
    assert args["scenic_name"] == "西湖"
    assert args["ticket_type"] == "成人票"


def test_inventory_spec_compose_success_result_has_neutral_facts():
    intent = QueryIntent(
        query_kind="inventory_query",
        scenic_name="西湖",
        date="2026-04-16",
        ticket_type=None,
        time_range=None,
    )

    result = inventory_query_spec.compose_success_result(
        _request(),
        intent,
        {
            "scenic_name": "West Lake Scenic Area",
            "date": "2026-04-16",
            "items": [{"ticket_name": "West Lake Adult", "stock": 20}],
            "total_stock": 20,
            "has_available": True,
        },
    )

    assert result.task_stage == "completed"
    assert result.facts["query_kind"] == "inventory_query"
    assert result.facts["tool_name"] == "query_ticket_inventory"
    assert "query_result" in result.facts
    assert "有票" in result.reply_draft


def test_inventory_spec_compose_failure_result():
    intent = QueryIntent(query_kind="inventory_query", scenic_name="西湖", date="2026-04-16")

    result = inventory_query_spec.compose_failure_result(
        _request(),
        intent,
        "SCENIC_NOT_MATCHED",
        "未能匹配到对应景区",
    )

    assert result.task_stage == "querying"
    assert result.facts["error_code"] == "SCENIC_NOT_MATCHED"
    assert result.facts["message"] == "未能匹配到对应景区"
    assert "库存查询失败" in result.reply_draft


