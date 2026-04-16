"""本文件用于实现查询所有订单的工具。"""

from app.integrations.ticketing import TicketingIntegrationError, ticketing_client
from app.tools.schemas import QueryAllOrdersInput, ToolResult


def query_all_orders(input_data: QueryAllOrdersInput) -> ToolResult:
    """查询用户的所有订单，要求携带认证 token。"""
    if not input_data.auth_token:
        return ToolResult(success=False, data={}, message="请先登录后再查询订单列表。", error_code="AUTH_REQUIRED")

    try:
        orders_data = ticketing_client.get_all_orders(auth_token=input_data.auth_token)
        return ToolResult(success=True, data={"orders": orders_data}, message="success")
    except TicketingIntegrationError as exc:
        error_code = exc.code
        message = exc.message
        if exc.code == "AUTH_REQUIRED":
            error_code = "AUTH_REQUIRED"
            message = "请先登录后再查询订单列表。"
        return ToolResult(success=False, data={}, message=message, error_code=error_code)