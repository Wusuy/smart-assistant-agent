"""本文件用于实现主链图编排执行器。

本文件的作用是按 Main Agent 的结构化决策调度 SubAgent，
并在需要澄清时直接短路返回澄清结果。
"""

import logging

from app.agents.booking_agent.service import booking_agent_service
from app.agents.knowledge_agent.service import knowledge_agent_service
from app.agents.main_agent.service import main_agent_service
from app.agents.planning_agent.service import planning_agent_service
from app.agents.query_agent.service import query_agent_service
from app.agents.shared.models import AgentRequest, AgentResult
from app.state.task.models import TaskState
from app.state.task.service import task_state_service


logger = logging.getLogger(__name__)


class AgentGraphRunner:
    """主链编排执行器。"""

    @staticmethod
    @staticmethod
    def _log_event(
            event: str,
            request: AgentRequest,
            agent_name: str | None = None,
            task_type: str | None = None,
            task_stage: str | None = None,
    ) -> None:
        try:
            state = TaskState.model_validate(request.state)
        except Exception:
            state = TaskState()

        effective_task_type = task_type if task_type is not None else state.task_type
        effective_task_stage = task_stage if task_stage is not None else state.task_stage

        logger.info(
            "Event: %s\n"
            "  Trace ID: %s\n"
            "  Session ID: %s\n"
            "  Agent: %s\n"
            "  Task Type: %s\n"
            "  Task Stage: %s",
            event,
            request.trace_id,
            request.session_id,
            agent_name,
            effective_task_type,
            effective_task_stage,
        )

    def run(self, request: AgentRequest) -> AgentResult:
        self._log_event("request_received", request)
        state = TaskState.model_validate(request.state)

        decision = main_agent_service.decide(request)
        self._log_event(
            "main_decision_made",
            request,
            agent_name=decision.agent_name,
            task_type=decision.task_type,
            task_stage=decision.task_stage,
        )

        state.task_type = decision.task_type
        state.task_stage = decision.task_stage
        task_state_service.save_task_state(request.session_id, state)

        routed = request.model_copy(
            update={
                "task_type": decision.task_type,
                "task_stage": decision.task_stage,
                "state": state.model_dump(),
            }
        )

        if decision.needs_clarification:
            result = AgentResult(
                trace_id=request.trace_id,
                agent_name="main",
                task_type=decision.task_type,
                task_stage=decision.task_stage,
                reply_draft=decision.clarification_prompt or "我需要更多信息来继续处理，请补充关键信息。",
            )
            self._log_event(
                "clarification_short_circuit",
                request,
                agent_name="main",
                task_type=result.task_type,
                task_stage=result.task_stage,
            )
            self._log_event(
                "reply_ready",
                request,
                agent_name=result.agent_name,
                task_type=result.task_type,
                task_stage=result.task_stage,
            )
            return result

        if decision.agent_name == "main":
            # Main Agent 自己处理
            result = main_agent_service.handle(routed, decision).model_copy(update={"trace_id": request.trace_id})
            
            state.task_type = result.task_type
            state.task_stage = result.task_stage
            state.recent_results.append(
                {
                    "agent_name": result.agent_name,
                    "task_type": result.task_type,
                    "task_stage": result.task_stage,
                    "summary": result.reply_draft,
                }
            )
            task_state_service.save_task_state(request.session_id, state)
            self._log_event(
                "main_agent_handled",
                request,
                agent_name=result.agent_name,
                task_type=result.task_type,
                task_stage=result.task_stage,
            )
        else:
            handlers = {
                "knowledge": knowledge_agent_service.handle,
                "query": query_agent_service.handle,
                "booking": booking_agent_service.handle,
                "planning": planning_agent_service.handle,
            }
            handler = handlers.get(decision.agent_name)
            if handler is None:
                raise RuntimeError("ROUTE_DECISION_ERROR")

            self._log_event(
                "subagent_routed",
                request,
                agent_name=decision.agent_name,
                task_type=decision.task_type,
                task_stage=decision.task_stage,
            )

            result = handler(routed).model_copy(update={"trace_id": request.trace_id})

            state.task_type = result.task_type
            state.task_stage = result.task_stage
            state.recent_results.append(
                {
                    "agent_name": result.agent_name,
                    "task_type": result.task_type,
                    "task_stage": result.task_stage,
                    "summary": result.reply_draft,
                }
            )
            task_state_service.save_task_state(request.session_id, state)
            self._log_event(
                "subagent_completed",
                request,
                agent_name=result.agent_name,
                task_type=result.task_type,
                task_stage=result.task_stage,
            )

        # 使用最新的状态更新 routed 请求对象，确保 finalize 使用最新的状态
        updated_routed = routed.model_copy(
            update={"state": state.model_dump()}
        )
        finalized = main_agent_service.finalize(updated_routed, result)
        self._log_event(
            "reply_ready",
            updated_routed,
            agent_name=finalized.agent_name,
            task_type=finalized.task_type,
            task_stage=finalized.task_stage,
        )
        return finalized


agent_graph_runner = AgentGraphRunner()