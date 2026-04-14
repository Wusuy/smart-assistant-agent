"""本文件用于验证 Runtime 的 task+history 上下文装载与回写行为。"""

from app.agents.shared.models import AgentResult
from app.api.schemas.chat import ChatRequest
from app.orchestration.runtime.chat_runtime import chat_runtime
from app.state.history.models import HistoryMessage
from app.state.task.models import TaskState


def test_runtime_loads_task_and_history_into_agent_request(monkeypatch):
    monkeypatch.setattr(
        "app.orchestration.runtime.chat_runtime.task_state_service.load_task_state",
        lambda _session_id: TaskState(task_type="ticket_query", task_stage="querying", slots={"scenic_name": "西湖"}),
    )
    monkeypatch.setattr(
        "app.orchestration.runtime.chat_runtime.history_state_service.load_recent_messages",
        lambda _session_id: [
            HistoryMessage(role="user", content="上轮问题", created_at="2026-04-12T08:00:00Z"),
            HistoryMessage(role="assistant", content="上轮回复", created_at="2026-04-12T08:00:01Z"),
        ],
    )

    captured: dict = {}

    def fake_run(agent_request):
        captured["state"] = agent_request.state
        captured["history"] = agent_request.history
        return AgentResult(
            trace_id=agent_request.trace_id,
            agent_name="main",
            task_type="ticket_query",
            task_stage="querying",
            reply_draft="测试回复",
        )

    monkeypatch.setattr("app.orchestration.runtime.chat_runtime.agent_graph_runner.run", fake_run)
    monkeypatch.setattr("app.orchestration.runtime.chat_runtime.reply_composer.compose", lambda result: result.reply_draft)
    monkeypatch.setattr("app.orchestration.runtime.chat_runtime.history_state_service.append_message", lambda *args, **kwargs: None)

    chat_runtime.handle(ChatRequest(session_id="s1", user_id="u1", message="帮我查票"))

    assert captured["state"]["slots"]["scenic_name"] == "西湖"
    assert len(captured["history"]) == 2
    assert captured["history"][0]["role"] == "user"


def test_runtime_appends_user_and_assistant_history(monkeypatch):
    monkeypatch.setattr("app.orchestration.runtime.chat_runtime.task_state_service.load_task_state", lambda _sid: TaskState())
    monkeypatch.setattr("app.orchestration.runtime.chat_runtime.history_state_service.load_recent_messages", lambda _sid: [])

    monkeypatch.setattr(
        "app.orchestration.runtime.chat_runtime.agent_graph_runner.run",
        lambda request: AgentResult(
            trace_id=request.trace_id,
            agent_name="main",
            task_type="conversation_control",
            task_stage="completed",
            reply_draft="你好",
        ),
    )
    monkeypatch.setattr("app.orchestration.runtime.chat_runtime.reply_composer.compose", lambda result: "最终回复")

    appended: list[tuple[str, str, str]] = []

    def fake_append(session_id: str, role: str, content: str):
        appended.append((session_id, role, content))

    monkeypatch.setattr("app.orchestration.runtime.chat_runtime.history_state_service.append_message", fake_append)

    chat_runtime.handle(ChatRequest(session_id="s2", user_id="u2", message="你好"))

    assert appended[0] == ("s2", "user", "你好")
    assert appended[1] == ("s2", "assistant", "最终回复")

