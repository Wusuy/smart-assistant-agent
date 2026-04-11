from app.agents.shared.models import AgentDecision, AgentRequest, AgentResult


class MainAgentService:
    def decide(self, request: AgentRequest) -> AgentDecision:
        message = request.user_message
        if "规划" in message or "路线" in message or "行程" in message:
            return AgentDecision(agent_name="planning", task_type="trip_planning", task_stage="planning")
        if "预约" in message or "下单" in message or "改签" in message or "取消" in message:
            return AgentDecision(agent_name="booking", task_type="booking_execution", task_stage="slot_collection")
        if "库存" in message or "订单" in message or "票种" in message:
            return AgentDecision(agent_name="query", task_type="ticket_query", task_stage="querying")
        return AgentDecision(agent_name="knowledge", task_type="knowledge_consultation", task_stage="answering")

    def finalize(self, request: AgentRequest, result: AgentResult) -> AgentResult:
        return result


main_agent_service = MainAgentService()
