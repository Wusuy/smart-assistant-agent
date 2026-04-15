"""本文件用于验证 Query 真实闭环的主流程门禁。"""

import pytest

from app.agents.main_agent.service import main_agent_service
from app.agents.shared.models import AgentDecision, AgentRequest
from app.capabilities.llm import llm_client
from app.orchestration.graph.runner import agent_graph_runner
from app.state.task.models import TaskState
from app.state.task.service import TaskStateService
from app.tools.schemas import ToolResult


class _InMemoryTaskStore:
    def __init__(self):
        self.data: dict[str, TaskState] = {}

    def load(self, session_id: str) -> TaskState | None:
        return self.data.get(session_id)

    def save(self, session_id: str, state: TaskState) -> None:
        self.data[session_id] = state


def test_inventory_query_happy_path(monkeypatch: pytest.MonkeyPatch):
    store = _InMemoryTaskStore()
    service = TaskStateService(store=store)  # type: ignore[arg-type]
    monkeypatch.setattr("app.orchestration.graph.runner.task_state_service", service)

    monkeypatch.setattr(
        main_agent_service,
        "decide",
        lambda _request: AgentDecision(
            agent_name="query",
            task_type="ticket_query",
            task_stage="querying",
            needs_clarification=False,
            clarification_prompt=None,
            decision_source="llm",
        ),
    )

    monkeypatch.setattr(
        llm_client,
        "invoke_json",
        lambda **_kwargs: {
            "query_kind": "inventory_query",
            "scenic_name": "西湖",
            "date": "2026-04-15",
            "ticket_type": None,
            "time_range": None,
        },
    )

    called: dict[str, str] = {}

    def fake_call(tool_name: str, arguments: dict) -> ToolResult:
        called["tool"] = tool_name
        assert arguments["scenic_name"] == "西湖"
        return ToolResult(
            success=True,
            data={
                "scenic_name": "西湖",
                "date": "2026-04-15",
                "items": [{"ticket_id": 1, "stock": 32}],
                "total_stock": 32,
                "has_available": True,
            },
            message="success",
        )

    monkeypatch.setattr("app.agents.query_agent.service.tool_gateway.call", fake_call)

    result = agent_graph_runner.run(
        AgentRequest(
            trace_id="t-query-1",
            session_id="s-query-1",
            user_id="u1",
            user_message="明天西湖还有票吗？",
            state={},
            history=[],
        )
    )

    assert called["tool"] == "query_ticket_inventory"
    assert result.agent_name == "query"
    assert result.task_type == "ticket_query"
    assert result.facts["query_kind"] == "inventory_query"


def test_knowledge_question_should_not_route_to_query(monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setattr(
        llm_client,
        "invoke_json",
        lambda **_kwargs: {
            "agent_name": "knowledge",
            "task_type": "knowledge_consultation",
            "task_stage": "answering",
            "needs_clarification": False,
            "clarification_prompt": None,
            "decision_source": "llm",
        },
    )

    decision = main_agent_service.decide(
        AgentRequest(
            trace_id="t-main-1",
            session_id="s-main-1",
            user_id="u1",
            user_message="西湖门票政策是什么？",
            state={},
            history=[],
        )
    )

    assert decision.agent_name == "knowledge"


def test_insufficient_query_info_should_be_clarified_by_main(monkeypatch: pytest.MonkeyPatch):
    store = _InMemoryTaskStore()
    service = TaskStateService(store=store)  # type: ignore[arg-type]
    monkeypatch.setattr("app.orchestration.graph.runner.task_state_service", service)

    monkeypatch.setattr(
        main_agent_service,
        "decide",
        lambda _request: AgentDecision(
            agent_name="query",
            task_type="ticket_query",
            task_stage="understanding",
            needs_clarification=True,
            clarification_prompt="请告诉我要查询哪个景区和哪天。",
            decision_source="llm",
        ),
    )

    called = {"query": False}

    def fake_query_handle(_request: AgentRequest):
        called["query"] = True
        raise AssertionError("should not be called")

    monkeypatch.setattr("app.orchestration.graph.runner.query_agent_service.handle", fake_query_handle)

    result = agent_graph_runner.run(
        AgentRequest(
            trace_id="t-main-clarify",
            session_id="s-main-clarify",
            user_id="u1",
            user_message="帮我查库存",
            state={},
            history=[],
        )
    )

    assert result.agent_name == "main"
    assert called["query"] is False


