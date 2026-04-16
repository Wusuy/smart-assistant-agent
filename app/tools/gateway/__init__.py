from pydantic import ValidationError

from app.tools.registry import TOOL_REGISTRY
from app.tools.schemas import QueryOrderStatusInput, QueryTicketInventoryInput, QueryAllOrdersInput, ToolResult


TOOL_INPUT_SCHEMAS = {
	"query_ticket_inventory": QueryTicketInventoryInput,
	"query_order_status": QueryOrderStatusInput,
	"query_all_orders": QueryAllOrdersInput,
}


class ToolGateway:
	"""统一工具调用入口。"""

	def call(self, tool_name: str, arguments: dict) -> ToolResult:
		handler = TOOL_REGISTRY.get(tool_name)
		if handler is None:
			raise ValueError("TOOL_NOT_FOUND")

		input_model = TOOL_INPUT_SCHEMAS.get(tool_name)
		if input_model is None:
			raise ValueError("TOOL_SCHEMA_NOT_FOUND")

		try:
			parsed = input_model.model_validate(arguments)
		except ValidationError as exc:
			raise ValueError("TOOL_INPUT_INVALID") from exc

		return handler(parsed)


tool_gateway = ToolGateway()