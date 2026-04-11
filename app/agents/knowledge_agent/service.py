from app.agents.shared.models import AgentRequest, AgentResult


class KnowledgeAgentService:
    def handle(self, request: AgentRequest) -> AgentResult:
        return AgentResult(
            agent_name="knowledge",
            task_type=request.task_type or "knowledge_consultation",
            task_stage=request.task_stage or "answering",
            reply_draft="知识型回答能力待接入。",
        )


knowledge_agent_service = KnowledgeAgentService()
