from app.agents.booking_agent.service import booking_agent_service
from app.agents.knowledge_agent.service import knowledge_agent_service
from app.agents.main_agent.service import main_agent_service
from app.agents.planning_agent.service import planning_agent_service
from app.agents.query_agent.service import query_agent_service
from app.agents.shared.models import AgentRequest, AgentResult


class AgentGraphRunner:
    def run(self, request: AgentRequest) -> AgentResult:
        decision = main_agent_service.decide(request)
        routed = request.model_copy(update={"task_type": decision.task_type, "task_stage": decision.task_stage})

        handlers = {
            "knowledge": knowledge_agent_service.handle,
            "query": query_agent_service.handle,
            "booking": booking_agent_service.handle,
            "planning": planning_agent_service.handle,
        }
        result = handlers[decision.agent_name](routed)
        return main_agent_service.finalize(routed, result)


agent_graph_runner = AgentGraphRunner()
