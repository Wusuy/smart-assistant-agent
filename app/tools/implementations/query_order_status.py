"""本文件用于实现订单状态查询工具。"""

from app.integrations.ticketing import TicketingIntegrationError, ticketing_client
from app.tools.schemas import QueryOrderStatusInput, ToolResult


def query_order_status(input_data: QueryOrderStatusInput) -> ToolResult:
    """按订单号查询订单状态，要求携带认证 token。"""
    if not input_data.auth_token:
        return ToolResult(success=False, data={}, message="请先登录后再查询订单状态。", error_code="AUTH_REQUIRED")
    if not input_data.order_no:
        return ToolResult(success=False, data={}, message="请提供订单号后再查询订单状态。", error_code="ORDER_NO_REQUIRED")

    try:
        order_data = ticketing_client.get_order_status(order_no=input_data.order_no, auth_token=input_data.auth_token)
        return ToolResult(success=True, data=order_data, message="success")
    except TicketingIntegrationError as exc:
        error_code = exc.code
        message = exc.message
        if exc.code in {"INTEGRATION_404", "ORDER_NOT_FOUND"}:
            error_code = "ORDER_NOT_FOUND"
            message = "未查询到对应订单，请确认订单号是否正确。"
        return ToolResult(success=False, data={}, message=message, error_code=error_code)

