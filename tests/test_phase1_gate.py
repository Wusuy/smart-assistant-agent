"""Phase 1 门禁测试：验证主链 trace、状态闭环与统一输出边界。"""

from uuid import UUID

import pytest

from app.agents.shared.models import AgentDecision, AgentRequest, AgentResult
from app.api.schemas.chat import ChatRequest
from app.orchestration.graph.runner import agent_graph_runner
from app.orchestration.runtime.chat_runtime import chat_runtime
from app.reply.composer import reply_composer
from app.state.task.models import TaskState
from app.state.task.service import TaskStateService, task_state_service


class _InMemoryStore:
    def __init__(self):
        self.data: dict[str, TaskState] = {}

    def load(self, session_id: str) -> TaskState | None:
        return self.data.get(session_id)

    def save(self, session_id: str, state: TaskState) -> None:
        self.data[session_id] = state


def test_trace_id_is_propagated_from_runtime_to_response(monkeypatch: pytest.MonkeyPatch):
    captured: dict[str, str] = {}

    monkeypatch.setattr(task_state_service, "load_task_state", lambda _sid: TaskState())

    def fake_run(request: AgentRequest) -> AgentResult:
        captured["trace_id"] = request.trace_id
        return AgentResult(
            trace_id=request.trace_id,
            agent_name="query",
            task_type="ticket_query",
            task_stage="querying",
            reply_draft="ok",
        )

    monkeypatch.setattr("app.orchestration.runtime.chat_runtime.agent_graph_runner.run", fake_run)

    response = chat_runtime.handle(ChatRequest(session_id="s1", user_id="u1", message="查库存"))
    UUID(captured["trace_id"])
    assert response.trace_id == captured["trace_id"]


def test_task_state_service_initializes_default_state():
    store = _InMemoryStore()
    service = TaskStateService(store=store)  # type: ignore[arg-type]

    state = service.load_task_state("new-session")

    assert state.task_type == "knowledge_consultation"
    assert store.load("new-session") is not None


def test_main_decision_updates_state(monkeypatch: pytest.MonkeyPatch):
    store = _InMemoryStore()
    service = TaskStateService(store=store)  # type: ignore[arg-type]
    monkeypatch.setattr("app.orchestration.graph.runner.task_state_service", service)

    monkeypatch.setattr(
        "app.orchestration.graph.runner.main_agent_service.decide",
        lambda _request: AgentDecision(
            agent_name="query",
            task_type="ticket_query",
            task_stage="querying",
            needs_clarification=True,
            clarification_prompt="请提供 ticketId",
            decision_source="llm",
        ),
    )

    result = agent_graph_runner.run(
        AgentRequest(trace_id="t-123", session_id="s1", user_id="u1", user_message="查库存", state={})
    )

    saved = service.load_task_state("s1")
    assert saved.task_type == "ticket_query"
    assert saved.task_stage == "querying"
    assert result.trace_id == "t-123"


def test_clarification_short_circuit_still_works(monkeypatch: pytest.MonkeyPatch):
    store = _InMemoryStore()
    service = TaskStateService(store=store)  # type: ignore[arg-type]
    monkeypatch.setattr("app.orchestration.graph.runner.task_state_service", service)

    monkeypatch.setattr(
        "app.orchestration.graph.runner.main_agent_service.decide",
        lambda _request: AgentDecision(
            agent_name="query",
            task_type="ticket_query",
            task_stage="understanding",
            needs_clarification=True,
            clarification_prompt="请先告诉我 ticketId",
            decision_source="llm",
        ),
    )

    called = {"subagent": False}

    def fake_handle(_request: AgentRequest) -> AgentResult:
        called["subagent"] = True
        return AgentResult(
            agent_name="query",
            task_type="ticket_query",
            task_stage="querying",
            reply_draft="不应被调用",
        )

    monkeypatch.setattr("app.orchestration.graph.runner.query_agent_service.handle", fake_handle)

    result = agent_graph_runner.run(
        AgentRequest(trace_id="t-clarify", session_id="s2", user_id="u2", user_message="查库存", state={})
    )
    assert called["subagent"] is False
    assert result.agent_name == "main"


def test_subagent_completion_appends_recent_results(monkeypatch: pytest.MonkeyPatch):
    store = _InMemoryStore()
    service = TaskStateService(store=store)  # type: ignore[arg-type]
    monkeypatch.setattr("app.orchestration.graph.runner.task_state_service", service)

    monkeypatch.setattr(
        "app.orchestration.graph.runner.main_agent_service.decide",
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
        "app.orchestration.graph.runner.query_agent_service.handle",
        lambda _request: AgentResult(
            agent_name="query",
            task_type="ticket_query",
            task_stage="querying",
            reply_draft="已查到库存",
        ),
    )

    agent_graph_runner.run(
        AgentRequest(trace_id="t-sub", session_id="s3", user_id="u3", user_message="查库存", state={})
    )

    saved = service.load_task_state("s3")
    assert len(saved.recent_results) == 1
    assert saved.recent_results[0]["summary"] == "已查到库存"


def test_reply_composer_is_still_single_output_exit(monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setattr(task_state_service, "load_task_state", lambda _sid: TaskState())

    monkeypatch.setattr(
        "app.orchestration.runtime.chat_runtime.agent_graph_runner.run",
        lambda _request: AgentResult(
            trace_id="t-compose",
            agent_name="knowledge",
            task_type="knowledge_consultation",
            task_stage="answering",
            reply_draft="草稿内容",
        ),
    )

    composed = {"called": 0}

    def fake_compose(result: AgentResult) -> str:
        composed["called"] += 1
        return f"COMPOSED:{result.reply_draft}"

    monkeypatch.setattr(reply_composer, "compose", fake_compose)

    response = chat_runtime.handle(ChatRequest(session_id="s4", user_id="u4", message="你好"))

    assert composed["called"] == 1
    assert response.reply == "COMPOSED:草稿内容"

