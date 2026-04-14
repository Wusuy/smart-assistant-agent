"""本文件用于实现聊天运行时组件。

本文件的作用是作为主链入口协调器，负责：
1. 状态管理：加载 TaskState（当前任务状态）和 HistoryState（历史对话记录）
2. 请求组装：生成 trace_id，整合状态信息到 AgentRequest
3. 执行流程：调用 AgentGraphRunner 和 ReplyComposer
4. 历史更新：将新对话追加到历史记录中
"""

import logging
from uuid import uuid4

from app.agents.shared.models import AgentRequest
from app.api.schemas.chat import ChatRequest, ChatResponse
from app.orchestration.graph.runner import agent_graph_runner
from app.reply.composer import reply_composer
from app.state.history.service import history_state_service
from app.state.task.service import task_state_service


logger = logging.getLogger(__name__)


class ChatRuntime:
    def handle(self, request: ChatRequest) -> ChatResponse:
        trace_id = uuid4().hex
        task_state = task_state_service.load_task_state(request.session_id)
        try:
            recent_history = history_state_service.load_recent_messages(request.session_id)
        except Exception:
            logger.exception("load_history_failed trace_id=%s session_id=%s", trace_id, request.session_id)
            recent_history = []

        agent_request = AgentRequest(
            trace_id=trace_id,
            session_id=request.session_id,
            user_id=request.user_id,
            user_message=request.message,
            auth_token=request.auth_token,
            state=task_state.model_dump(),
            history=[msg.model_dump() for msg in recent_history],
        )
        result = agent_graph_runner.run(agent_request)
        reply = reply_composer.compose(result)

        try:
            history_state_service.append_message(request.session_id, role="user", content=request.message)
            history_state_service.append_message(request.session_id, role="assistant", content=reply)
        except Exception:
            logger.exception("append_history_failed trace_id=%s session_id=%s", trace_id, request.session_id)

        return ChatResponse(
            session_id=request.session_id,
            reply=reply,
            task_type=result.task_type,
            task_stage=result.task_stage,
            trace_id=result.trace_id or trace_id,
        )


chat_runtime = ChatRuntime()