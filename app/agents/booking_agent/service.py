from app.agents.shared.models import AgentRequest, AgentResult


class BookingAgentService:
    def handle(self, request: AgentRequest) -> AgentResult:
        return AgentResult(
            agent_name="booking",
            task_type=request.task_type or "booking_execution",
            task_stage=request.task_stage or "slot_collection",
            reply_draft="预约型能力待接入。",
        )


booking_agent_service = BookingAgentService()
