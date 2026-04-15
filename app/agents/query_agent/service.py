"""本文件用于实现 Query Agent 的真实只读查询闭环。"""

import json
from datetime import UTC, datetime
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, ValidationError

from app.agents.shared.models import AgentRequest, AgentResult
from app.capabilities.llm import llm_client
from app.tools.gateway import tool_gateway


class QueryIntent(BaseModel):
    query_kind: Literal["inventory_query"]
    scenic_name: str
    date: str
    ticket_type: str | None = None
    time_range: str | None = None


class QueryAgentService:
    def _load_prompt(self) -> str:
        prompt_path = (
            Path(__file__).resolve().parents[2]
            / "capabilities"
            / "llm"
            / "prompts"
            / "query_agent_prompt.md"
        )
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
        return (
            "请基于以下上下文输出查询意图 JSON，不要输出解释文字。\n"
            + json.dumps(payload, ensure_ascii=False)
        )

    @staticmethod
    def _compose_reply(query_kind: str, tool_data: dict) -> str:
        if query_kind == "inventory_query":
            return QueryAgentService._compose_inventory_reply(tool_data)
        return "查询已完成。"

    @staticmethod
    def _compose_inventory_reply(tool_data: dict) -> str:
        scenic_name = str(tool_data.get("scenic_name") or "该景区")
        date = str(tool_data.get("date") or "目标日期")
        requested_ticket_type = tool_data.get("ticket_type")
        items = tool_data.get("items") or []
        total_stock = int(tool_data.get("total_stock") or 0)

        # 没有可展示票项，或总库存为 0
        if not items or total_stock <= 0:
            return f"已查询到{scenic_name}在{date}暂无可用余票。"

        # 用户未指定票种：返回票种概览
        if not requested_ticket_type:
            parts: list[str] = []
            for item in items:
                ticket_name = str(
                    item.get("ticket_name") or item.get("ticket_type") or "票种"
                )
                stock = int(item.get("stock") or 0)
                parts.append(f"{ticket_name}约 {stock} 张")

            summary = "，".join(parts)
            return f"已查询到{scenic_name}在{date}有票：{summary}。"

        # 用户指定了票种，且只命中一个
        if len(items) == 1:
            item = items[0]
            ticket_name = str(
                item.get("ticket_name") or item.get("ticket_type") or "该票种"
            )
            stock = int(item.get("stock") or 0)
            return f"已查询到{scenic_name}在{date}的{ticket_name}当前余量约为 {stock} 张。"

        # 用户指定了票种，但命中多个候选时，返回概览
        parts: list[str] = []
        for item in items:
            ticket_name = str(
                item.get("ticket_name") or item.get("ticket_type") or "票种"
            )
            stock = int(item.get("stock") or 0)
            parts.append(f"{ticket_name}约 {stock} 张")

        summary = "，".join(parts)
        return f"已查询到{scenic_name}在{date}的相关票种有票：{summary}。"

    def handle(self, request: AgentRequest) -> AgentResult:
        try:
            intent_payload = llm_client.invoke_json(
                system_prompt=self._load_prompt(),
                user_prompt=self._build_user_prompt(request),
            )
            print(f"Query Agent LLM raw output: {intent_payload}")
            intent = QueryIntent.model_validate(intent_payload)
        except (ValidationError, ValueError, OSError) as exc:
            return AgentResult(
                trace_id=request.trace_id,
                agent_name="query",
                task_type="ticket_query",
                task_stage="clarifying",
                reply_draft="查询参数理解失败，请补充景区和日期后重试。",
                facts={
                    "error_code": "QUERY_INTENT_INVALID",
                    "detail": str(exc),
                },
            )

        try:
            tool_result = tool_gateway.call(
                tool_name="query_ticket_inventory",
                arguments={
                    "trace_id": request.trace_id,
                    "scenic_name": intent.scenic_name,
                    "date": intent.date,
                    "ticket_type": intent.ticket_type,
                    "time_range": intent.time_range,
                },
            )
        except ValueError as exc:
            return AgentResult(
                trace_id=request.trace_id,
                agent_name="query",
                task_type="ticket_query",
                task_stage="failed",
                reply_draft="库存查询工具调用失败，请稍后再试。",
                facts={"error_code": str(exc)},
            )

        if not tool_result.success:
            return AgentResult(
                trace_id=request.trace_id,
                agent_name="query",
                task_type="ticket_query",
                task_stage="failed",
                reply_draft=f"库存查询失败：{tool_result.message}",
                facts={
                    "query_kind": intent.query_kind,
                    "tool_name": "query_ticket_inventory",
                    "error_code": tool_result.error_code,
                    "message": tool_result.message,
                },
            )

        return AgentResult(
            trace_id=request.trace_id,
            agent_name="query",
            task_type="ticket_query",
            task_stage="completed",
            reply_draft=self._compose_reply(intent.query_kind, tool_result.data),
            facts={
                "query_kind": intent.query_kind,
                "tool_name": "query_ticket_inventory",
                "query_result": tool_result.data,
            },
        )


query_agent_service = QueryAgentService()