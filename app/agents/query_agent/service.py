"""本文件用于实现 Query Agent 的统一主流程。"""

import logging
import json
from datetime import UTC, datetime
from pathlib import Path

from pydantic import ValidationError

from app.agents.query_agent.models import QueryIntent
from app.agents.query_agent.specs import QUERY_SPECS
from app.agents.shared.models import AgentRequest, AgentResult
from app.capabilities.llm import llm_client
from app.tools.gateway import tool_gateway


class QueryAgentService:
    def __init__(self):
        self.logger = logging.getLogger(__name__)

    def _load_prompt(self) -> str:
        prompt_path = Path(__file__).resolve().parents[2] / "capabilities" / "llm" / "prompts" / "query_agent_prompt.md"
        return prompt_path.read_text(encoding="utf-8")

    @staticmethod
    def _build_user_prompt(request: AgentRequest) -> str:
        payload = {
            "today": datetime.now(UTC).strftime("%Y-%m-%d"),
            "trace_id": request.trace_id,
            "session_id": request.session_id,
            "user_message": request.user_message,
            "state": request.state,
            "history": request.history,
        }
        return "请基于以下上下文输出查询意图 JSON，不要输出解释文字。\n" + json.dumps(payload, ensure_ascii=False)

    def handle(self, request: AgentRequest) -> AgentResult:
        try:
            intent_payload = llm_client.invoke_json(
                system_prompt=self._load_prompt(),
                user_prompt=self._build_user_prompt(request),
            )
            print(f"Query Agent LLM raw output: {intent_payload}")
            intent = QueryIntent.model_validate(intent_payload)
        except (ValidationError, ValueError, OSError) as exc:
            self.logger.error(f"Query Agent handle error: {type(exc).__name__}: {str(exc)}", exc_info=False)
            return AgentResult(
                trace_id=request.trace_id,
                agent_name="query",
                task_type="ticket_query",
                task_stage="querying",
                reply_draft="查询服务暂时不可用，请稍后再试。",
                facts={"error_code": "QUERY_INTENT_INVALID", "detail": str(exc)},
            )

        spec = QUERY_SPECS.get(intent.query_kind)
        if spec is None:
            return AgentResult(
                trace_id=request.trace_id,
                agent_name="query",
                task_type="ticket_query",
                task_stage="querying",
                reply_draft="当前暂不支持该查询类型。",
                facts={"error_code": "UNSUPPORTED_QUERY_KIND", "query_kind": intent.query_kind},
            )

        try:
            arguments = spec.build_arguments(request, intent)
            tool_result = tool_gateway.call(tool_name=spec.tool_name, arguments=arguments)
        except ValueError as exc:
            self.logger.error(f"Query Agent tool call error: {type(exc).__name__}: {str(exc)}", exc_info=True)
            return spec.compose_failure_result(request, intent, str(exc), "查询工具调用失败，请稍后再试。")

        if not tool_result.success:
            return spec.compose_failure_result(
                request,
                intent,
                tool_result.error_code or "TOOL_EXECUTION_FAILED",
                tool_result.message,
            )

        return spec.compose_success_result(request, intent, tool_result.data)


query_agent_service = QueryAgentService()