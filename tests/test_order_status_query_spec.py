"""本文件用于验证 order_status_query_spec 的差异逻辑。"""

from app.agents.query_agent.models import QueryIntent
from app.agents.query_agent.specs import order_status_query_spec
from app.agents.shared.models import AgentRequest


def _request(auth_token: str | None = None) -> AgentRequest:
    return AgentRequest(
        trace_id="t-order-spec",
        session_id="s-order-spec",
        user_id="u1",
        user_message="帮我查订单状态",
        auth_token=auth_token,
        state={},
        history=[],
    )


def test_order_spec_build_arguments_success():
    intent = QueryIntent(query_kind="order_status_query", order_no="ORD202604150001")

    arguments = order_status_query_spec.build_arguments(_request(auth_token="token-abc"), intent)

    assert arguments["trace_id"] == "t-order-spec"
    assert arguments["order_no"] == "ORD202604150001"
    assert arguments["auth_token"] == "token-abc"


def test_order_spec_build_arguments_auth_required():
    intent = QueryIntent(query_kind="order_status_query", order_no="ORD202604150001")

    try:
        order_status_query_spec.build_arguments(_request(auth_token=None), intent)
        assert False, "should raise"
    except ValueError as exc:
        assert str(exc) == "AUTH_REQUIRED"


def test_order_spec_build_arguments_order_no_required():
    intent = QueryIntent(query_kind="order_status_query", order_no=None)

    try:
        order_status_query_spec.build_arguments(_request(auth_token="token-abc"), intent)
        assert False, "should raise"
    except ValueError as exc:
        assert str(exc) == "ORDER_NO_REQUIRED"


def test_order_spec_compose_success_result():
    intent = QueryIntent(query_kind="order_status_query", order_no="ORD202604150001")

    result = order_status_query_spec.compose_success_result(
        _request(auth_token="token-abc"),
        intent,
        {
            "orderNo": "ORD202604150001",
            "status": "USED",
            "scenicName": "West Lake Scenic Area",
            "visitDate": "2026-04-16",
        },
    )

    assert result.task_stage == "completed"
    assert result.facts["query_kind"] == "order_status_query"
    assert result.facts["tool_name"] == "query_order_status"
    assert "query_result" in result.facts
    assert "ORD202604150001" in result.reply_draft


def test_order_spec_compose_failure_result():
    intent = QueryIntent(query_kind="order_status_query", order_no="ORD202604150001")

    result = order_status_query_spec.compose_failure_result(
        _request(auth_token="token-abc"),
        intent,
        "ORDER_NOT_FOUND",
        "not found",
    )

    assert result.task_stage == "querying"
    assert result.facts["error_code"] == "ORDER_NOT_FOUND"
    assert "未查询到对应订单" in result.reply_draft

