from app.agents.shared.models import AgentRequest, AgentResult


class QueryAgentService:
    def handle(self, request: AgentRequest) -> AgentResult:
        return AgentResult(
            agent_name="query",
            task_type=request.task_type or "ticket_query",
            task_stage=request.task_stage or "querying",
            reply_draft="查询型能力待接入。",
        )


query_agent_service = QueryAgentService()
