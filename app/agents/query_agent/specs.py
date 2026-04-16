"""本文件用于定义 Query 的差异注入策略（spec）注册表。"""

from dataclasses import dataclass
from typing import Callable

from app.agents.query_agent.models import QueryIntent
from app.agents.shared.models import AgentRequest, AgentResult


@dataclass(frozen=True)
class QuerySpec:
    query_kind: str
    tool_name: str
    build_arguments: Callable[[AgentRequest, QueryIntent], dict]
    compose_success_result: Callable[[AgentRequest, QueryIntent, dict], AgentResult]
    compose_failure_result: Callable[[AgentRequest, QueryIntent, str, str], AgentResult]


def _build_inventory_arguments(request: AgentRequest, intent: QueryIntent) -> dict:
    if not intent.scenic_name or not intent.date:
        raise ValueError("MISSING_REQUIRED_QUERY_PARAMS")

    return {
        "trace_id": request.trace_id,
        "scenic_name": intent.scenic_name,
        "date": intent.date,
        "ticket_type": intent.ticket_type,
        "time_range": intent.time_range,
    }


def _compose_inventory_reply(intent: QueryIntent, tool_data: dict) -> str:
    scenic_name = str(tool_data.get("scenic_name") or intent.scenic_name or "该景区")
    date = str(tool_data.get("date") or intent.date or "目标日期")
    items = tool_data.get("items") if isinstance(tool_data.get("items"), list) else []

    normalized_items: list[dict] = []
    for item in items:
        if not isinstance(item, dict):
            continue
        ticket_name = str(item.get("ticket_name") or item.get("ticket_type") or "票种")
        stock = int(item.get("stock") or 0)
        normalized_items.append(
            {
                "ticket_name": ticket_name,
                "stock": stock,
            }
        )

    if not normalized_items:
        return f"已查询到{scenic_name}在{date}暂无可用余票。"

    available_items = [item for item in normalized_items if item["stock"] > 0]
    if not available_items:
        return f"已查询到{scenic_name}在{date}暂无可用余票。"

    # 用户指定了票种：优先聚焦该票种命中的结果
    if intent.ticket_type:
        if len(available_items) == 1:
            item = available_items[0]
            return (
                f"已查询到{scenic_name}在{date}的{item['ticket_name']}当前余量约为"
                f"{item['stock']}张。"
            )

        parts = [f"{item['ticket_name']}约{item['stock']}张" for item in available_items]
        return f"已查询到{scenic_name}在{date}的相关票种有票：{'，'.join(parts)}。"

    # 用户未指定票种：直接展示各票种库存
    parts = [f"{item['ticket_name']}约{item['stock']}张" for item in available_items]
    return f"已查询到{scenic_name}在{date}有票：{'，'.join(parts)}。"


def _compose_inventory_success_result(request: AgentRequest, intent: QueryIntent, tool_data: dict) -> AgentResult:
    return AgentResult(
        trace_id=request.trace_id,
        agent_name="query",
        task_type="ticket_query",
        task_stage="completed",
        reply_draft=_compose_inventory_reply(intent, tool_data),
        facts={
            "query_kind": intent.query_kind,
            "tool_name": "query_ticket_inventory",
            "query_result": tool_data,
        },
    )


def _compose_inventory_failure_result(
    request: AgentRequest,
    intent: QueryIntent,
    error_code: str,
    message: str,
) -> AgentResult:
    final_message = message or "查询失败，请稍后再试。"
    return AgentResult(
        trace_id=request.trace_id,
        agent_name="query",
        task_type="ticket_query",
        task_stage="querying",
        reply_draft=f"库存查询失败：{final_message}",
        facts={
            "query_kind": intent.query_kind,
            "tool_name": "query_ticket_inventory",
            "error_code": error_code,
            "message": final_message,
        },
    )


def _build_order_status_arguments(request: AgentRequest, intent: QueryIntent) -> dict:
    if not request.auth_token:
        raise ValueError("AUTH_REQUIRED")
    if not intent.order_no:
        raise ValueError("ORDER_NO_REQUIRED")

    return {
        "trace_id": request.trace_id,
        "order_no": intent.order_no,
        "auth_token": request.auth_token,
    }


def _compose_order_status_reply(tool_data: dict) -> str:
    order_no = str(tool_data.get("order_no") or tool_data.get("orderNo") or "未知订单")
    status = str(tool_data.get("status") or "UNKNOWN")
    scenic_name = str(tool_data.get("scenic_name") or tool_data.get("scenicName") or "")
    visit_date = str(tool_data.get("visit_date") or tool_data.get("visitDate") or "")

    reply = f"已查询到订单 {order_no} 当前状态为 {status}。"
    if scenic_name:
        reply += f"景区为 {scenic_name}。"
    if visit_date:
        reply += f"出行日期为 {visit_date}。"
    return reply


def _compose_order_status_success_result(request: AgentRequest, intent: QueryIntent, tool_data: dict) -> AgentResult:
    return AgentResult(
        trace_id=request.trace_id,
        agent_name="query",
        task_type="ticket_query",
        task_stage="completed",
        reply_draft=_compose_order_status_reply(tool_data),
        facts={
            "query_kind": intent.query_kind,
            "tool_name": "query_order_status",
            "query_result": tool_data,
        },
    )


def _compose_order_status_failure_result(
    request: AgentRequest,
    intent: QueryIntent,
    error_code: str,
    message: str,
) -> AgentResult:
    normalized_message = message or "查询失败，请稍后再试。"
    if error_code == "AUTH_REQUIRED":
        normalized_message = "请先登录后再查询订单状态。"
    elif error_code == "ORDER_NO_REQUIRED":
        normalized_message = "请提供订单号后再查询订单状态。"
    elif error_code == "ORDER_NOT_FOUND":
        normalized_message = "未查询到对应订单，请确认订单号是否正确。"

    # 根据错误码设置不同的 stage
    task_stage = "failed"
    if error_code in {"AUTH_REQUIRED", "ORDER_NO_REQUIRED"}:
        task_stage = "clarifying"

    return AgentResult(
        trace_id=request.trace_id,
        agent_name="query",
        task_type="ticket_query",
        task_stage=task_stage,
        reply_draft=normalized_message,
        facts={
            "query_kind": intent.query_kind,
            "tool_name": "query_order_status",
            "error_code": error_code,
            "message": normalized_message,
        },
    )


def _build_order_list_arguments(request: AgentRequest, intent: QueryIntent) -> dict:
    if not request.auth_token:
        raise ValueError("AUTH_REQUIRED")

    return {
        "trace_id": request.trace_id,
        "auth_token": request.auth_token,
    }


def _compose_order_list_reply(tool_data: dict) -> str:
    orders = tool_data.get("orders", [])
    if not orders:
        return "您当前没有订单。"

    order_count = len(orders)
    
    # 构建订单预览信息
    preview_parts = []
    for i, order in enumerate(orders[:2]):  # 最多预览前2个订单
        order_no = str(order.get("order_no") or order.get("orderNo") or "未知订单")
        scenic_name = str(order.get("scenic_name") or order.get("scenicName") or "未知景区")
        status = str(order.get("status") or "未知状态")
        preview_parts.append(f"{i+1}. {order_no} - {scenic_name} ({status})")
    
    if order_count == 1:
        return f"您当前有 {order_count} 个订单：\n{preview_parts[0]}"
    
    if order_count == 2:
        return f"您当前共有 {order_count} 个订单：\n" + "\n".join(preview_parts)
    
    return f"您当前共有 {order_count} 个订单，最近2个订单：\n" + "\n".join(preview_parts)


def _compose_order_list_success_result(request: AgentRequest, intent: QueryIntent, tool_data: dict) -> AgentResult:
    return AgentResult(
        trace_id=request.trace_id,
        agent_name="query",
        task_type="ticket_query",
        task_stage="completed",
        reply_draft=_compose_order_list_reply(tool_data),
        facts={
            "query_kind": intent.query_kind,
            "tool_name": "query_all_orders",
            "query_result": tool_data,
        },
    )


def _compose_order_list_failure_result(
    request: AgentRequest,
    intent: QueryIntent,
    error_code: str,
    message: str,
) -> AgentResult:
    normalized_message = message or "查询失败，请稍后再试。"
    if error_code == "AUTH_REQUIRED":
        normalized_message = "请先登录后再查询订单列表。"

    # 根据错误码设置不同的 stage
    task_stage = "failed"
    if error_code in {"AUTH_REQUIRED", "ORDER_NO_REQUIRED"}:
        task_stage = "clarifying"

    return AgentResult(
        trace_id=request.trace_id,
        agent_name="query",
        task_type="ticket_query",
        task_stage=task_stage,
        reply_draft=normalized_message,
        facts={
            "query_kind": intent.query_kind,
            "tool_name": "query_all_orders",
            "error_code": error_code,
            "message": normalized_message,
        },
    )


inventory_query_spec = QuerySpec(
    query_kind="inventory_query",
    tool_name="query_ticket_inventory",
    build_arguments=_build_inventory_arguments,
    compose_success_result=_compose_inventory_success_result,
    compose_failure_result=_compose_inventory_failure_result,
)

order_status_query_spec = QuerySpec(
    query_kind="order_status_query",
    tool_name="query_order_status",
    build_arguments=_build_order_status_arguments,
    compose_success_result=_compose_order_status_success_result,
    compose_failure_result=_compose_order_status_failure_result,
)

order_list_query_spec = QuerySpec(
    query_kind="order_list_query",
    tool_name="query_all_orders",
    build_arguments=_build_order_list_arguments,
    compose_success_result=_compose_order_list_success_result,
    compose_failure_result=_compose_order_list_failure_result,
)


QUERY_SPECS: dict[str, QuerySpec] = {
    "inventory_query": inventory_query_spec,
    "order_status_query": order_status_query_spec,
    "order_list_query": order_list_query_spec,
}