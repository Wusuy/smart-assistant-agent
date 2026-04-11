from uuid import uuid4

from app.agents.shared.models import AgentRequest
from app.api.schemas.chat import ChatRequest, ChatResponse
from app.orchestration.graph.runner import agent_graph_runner
from app.reply.composer import reply_composer


class ChatRuntime:
    def handle(self, request: ChatRequest) -> ChatResponse:
        trace_id = uuid4().hex
        agent_request = AgentRequest(
            session_id=request.session_id,
            user_id=request.user_id,
            user_message=request.message,
            auth_token=request.auth_token,
        )
        result = agent_graph_runner.run(agent_request)
        reply = reply_composer.compose(result)
        return ChatResponse(
            session_id=request.session_id,
            reply=reply,
            task_type=result.task_type,
            task_stage=result.task_stage,
            trace_id=trace_id,
        )


chat_runtime = ChatRuntime()
