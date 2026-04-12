"""本文件用于实现主 Agent 的任务决策与结果收口逻辑。

本文件的作用是让 Main Agent 成为唯一任务中枢：
通过 LLM 进行结构化路由决策，并把领域结果统一交回主链。
"""

import json
from pathlib import Path

from pydantic import ValidationError

from app.agents.shared.models import AgentDecision, AgentRequest, AgentResult
from app.capabilities.llm import llm_client


class MainAgentService:
    """主 Agent 服务，负责全局决策与结果汇总。"""

    def _load_main_prompt(self) -> str:
        prompt_path = Path(__file__).resolve().parents[2] / "capabilities" / "llm" / "prompts" / "main_agent_prompt.md"
        return prompt_path.read_text(encoding="utf-8")

    @staticmethod
    def _build_user_prompt(request: AgentRequest) -> str:
        payload = {
            "session_id": request.session_id,
            "user_id": request.user_id,
            "user_message": request.user_message,
            "task_type": request.task_type,
            "task_stage": request.task_stage,
            "state": request.state,
        }
        return (
            "请基于以下上下文输出路由决策 JSON，不要输出解释文字。\n"
            f"{json.dumps(payload, ensure_ascii=False)}"
        )

    def decide(self, request: AgentRequest) -> AgentDecision:
        try:
            llm_output = llm_client.invoke_json(
                system_prompt=self._load_main_prompt(),
                user_prompt=self._build_user_prompt(request),
            )
            return AgentDecision.model_validate(llm_output)
        except (ValidationError, ValueError, OSError) as exc:
            raise RuntimeError("ROUTE_DECISION_ERROR") from exc

    def finalize(self, request: AgentRequest, result: AgentResult) -> AgentResult:
        """主链最终阶段直接回传结构化结果，交由 Reply Composer 统一装配。"""
        return result


main_agent_service = MainAgentService()
