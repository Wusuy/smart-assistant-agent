from app.agents.shared.models import AgentRequest, AgentResult


class PlanningAgentService:
    def handle(self, request: AgentRequest) -> AgentResult:
        return AgentResult(
            agent_name="planning",
            task_type=request.task_type or "trip_planning",
            task_stage=request.task_stage or "planning",
            reply_draft="规划型能力待接入。",
        )


planning_agent_service = PlanningAgentService()
