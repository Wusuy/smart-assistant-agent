"""本文件用于验证 Main Agent 的 LLM-first 路由行为。

本文件的作用是确保主链决策来源于结构化 LLM 输出，
并覆盖非法输出与澄清分支的关键行为。
"""

import pytest

from app.agents.main_agent.service import main_agent_service
from app.agents.shared.models import AgentDecision, AgentRequest
from app.capabilities.llm import llm_client
from app.orchestration.graph.runner import agent_graph_runner


def _build_request(message: str = "帮我查一下1号票库存") -> AgentRequest:
    return AgentRequest(trace_id="t-001", session_id="s1", user_id="u1", user_message=message)


def test_main_agent_decide_uses_llm_output(monkeypatch: pytest.MonkeyPatch):
    """验证 Main Agent 按 LLM 返回的结构化决策输出。"""

    def fake_invoke_json(system_prompt: str, user_prompt: str) -> dict:
        assert system_prompt
        assert user_prompt
        return {
            "agent_name": "query",
            "task_type": "ticket_query",
            "task_stage": "querying",
            "needs_clarification": False,
            "clarification_prompt": None,
            "decision_source": "llm",
        }

    monkeypatch.setattr(llm_client, "invoke_json", fake_invoke_json)

    decision = main_agent_service.decide(_build_request())
    assert decision.agent_name == "query"
    assert decision.needs_clarification is False


def test_main_agent_decide_rejects_invalid_agent(monkeypatch: pytest.MonkeyPatch):
    """验证 LLM 返回非法 agent_name 时抛出路由决策错误。"""

    def fake_invoke_json(system_prompt: str, user_prompt: str) -> dict:
        return {
            "agent_name": "invalid_agent",
            "task_type": "ticket_query",
            "task_stage": "querying",
            "needs_clarification": False,
            "clarification_prompt": None,
            "decision_source": "llm",
        }

    monkeypatch.setattr(llm_client, "invoke_json", fake_invoke_json)

    with pytest.raises(RuntimeError, match="ROUTE_DECISION_ERROR"):
        main_agent_service.decide(_build_request())


def test_runner_returns_clarification_without_subagent(monkeypatch: pytest.MonkeyPatch):
    """验证需要澄清时主链直接返回澄清结果，不调用子 Agent。"""

    def fake_decide(request: AgentRequest) -> AgentDecision:
        return AgentDecision(
            agent_name="query",
            task_type="ticket_query",
            task_stage="understanding",
            needs_clarification=True,
            clarification_prompt="请先告诉我你要查询的 ticketId。",
            decision_source="llm",
        )

    monkeypatch.setattr(main_agent_service, "decide", fake_decide)
    monkeypatch.setattr("app.orchestration.graph.runner.task_state_service.save_task_state", lambda *_args, **_kwargs: None)

    result = agent_graph_runner.run(_build_request("帮我查库存"))
    assert result.agent_name == "main"
    assert result.reply_draft == "请先告诉我你要查询的 ticketId。"

