"""本文件用于实现库存查询工具。"""

import logging
import re

from app.integrations.ticketing import TicketingIntegrationError, ticketing_client
from app.tools.schemas import QueryTicketInventoryInput, ToolResult


logger = logging.getLogger(__name__)

# Phase 2 最小兼容补充：只覆盖联调中高频简称，不扩展为大规模规则库。
SCENIC_ALIASES = {
    "西湖": ["west lake", "west lake scenic area"],
    "黄山": ["huangshan", "Yellow Mountain Scenic Area"],
}


def normalize_name(name: str) -> str:
    """名称规范化：轻量、可解释、语言无关。"""
    value = (name or "").strip().lower()
    value = re.sub(r"[\s_\-]+", " ", value)
    value = re.sub(r"[,.!?;:'\"()\[\]{}]", "", value)
    value = value.strip()

    weak_suffixes = ["景区", "scenic area", "tourist area", "park"]
    for suffix in weak_suffixes:
        if value.endswith(suffix):
            value = value[: -len(suffix)].strip()
    return value


def build_scenic_name_variants(scenic: dict) -> list[str]:
    """为候选景区构建可匹配名称集合。"""
    raw_name = str(scenic.get("scenicName") or "")
    variants = {raw_name, normalize_name(raw_name)}

    for alias_key, alias_values in SCENIC_ALIASES.items():
        normalized_alias = normalize_name(alias_key)
        normalized_raw = normalize_name(raw_name)
        if normalized_alias == normalized_raw:
            variants.update(alias_values)

    return [item for item in variants if item]


def match_scenic_name(user_scenic_name: str, scenic_list: list[dict]) -> tuple[dict | None, str]:
    """按三层策略匹配景区：精确 -> alias -> 轻量包含。"""
    user_norm = normalize_name(user_scenic_name)
    if not user_norm:
        return None, "no_match"

    exact_hits: list[dict] = []
    for scenic in scenic_list:
        variants = [normalize_name(item) for item in build_scenic_name_variants(scenic)]
        if user_norm in variants:
            exact_hits.append(scenic)

    if len(exact_hits) == 1:
        return exact_hits[0], "exact"
    if len(exact_hits) > 1:
        return None, "ambiguous"

    alias_hits: list[dict] = []
    for scenic in scenic_list:
        scenic_norm = normalize_name(str(scenic.get("scenicName") or ""))
        for alias_key, alias_values in SCENIC_ALIASES.items():
            if user_norm == normalize_name(alias_key):
                alias_norms = [normalize_name(item) for item in alias_values]
                if scenic_norm in alias_norms:
                    alias_hits.append(scenic)

    if len(alias_hits) == 1:
        return alias_hits[0], "alias"
    if len(alias_hits) > 1:
        return None, "ambiguous"

    contains_hits: list[dict] = []
    for scenic in scenic_list:
        variants = [normalize_name(item) for item in build_scenic_name_variants(scenic)]
        for variant in variants:
            if not variant:
                continue
            if user_norm in variant or variant in user_norm:
                contains_hits.append(scenic)
                break

    if len(contains_hits) == 1:
        return contains_hits[0], "contains"
    if len(contains_hits) > 1:
        return None, "ambiguous"
    return None, "no_match"


def resolve_scenic(user_scenic_name: str) -> dict:
    """拉取候选景区并执行匹配，返回唯一景区实体。"""
    scenic_list = ticketing_client.list_scenics()
    scenic, reason = match_scenic_name(user_scenic_name, scenic_list)
    if scenic is None and reason == "ambiguous":
        raise TicketingIntegrationError("SCENIC_MATCH_AMBIGUOUS", "匹配到多个可能景区，暂无法唯一确定")
    if scenic is None:
        raise TicketingIntegrationError("SCENIC_NOT_MATCHED", "未能匹配到对应景区")
    return scenic


def _match_ticket_type(ticket: dict, requested_ticket_type: str | None) -> bool:
    """最小票种匹配：仅在用户明确指定票种时生效。"""
    if not requested_ticket_type:
        return True

    request_norm = normalize_name(requested_ticket_type)
    type_text = normalize_name(str(ticket.get("ticketType") or ""))
    name_text = normalize_name(str(ticket.get("ticketName") or ""))
    return request_norm in type_text or request_norm in name_text


def query_ticket_inventory(input_data: QueryTicketInventoryInput) -> ToolResult:
    """执行库存查询并返回统一 ToolResult。"""
    trace_id = input_data.trace_id or "-"

    try:
        scenic_candidates = ticketing_client.list_scenics()
        scenic, reason = match_scenic_name(input_data.scenic_name, scenic_candidates)
        logger.info(
            "event=scenic_match trace_id=%s scenic_input=%s candidate_count=%s match_reason=%s",
            trace_id,
            input_data.scenic_name,
            len(scenic_candidates),
            reason,
        )

        if scenic is None and reason == "ambiguous":
            logger.warning(
                "event=scenic_match_failed trace_id=%s type=ambiguous_match scenic_input=%s",
                trace_id,
                input_data.scenic_name,
            )
            return ToolResult(
                success=False,
                data={},
                message="匹配到多个可能景区，暂无法唯一确定",
                error_code="SCENIC_MATCH_AMBIGUOUS",
            )
        if scenic is None:
            logger.warning(
                "event=scenic_match_failed trace_id=%s type=no_match scenic_input=%s",
                trace_id,
                input_data.scenic_name,
            )
            return ToolResult(
                success=False,
                data={},
                message="未能匹配到对应景区",
                error_code="SCENIC_NOT_MATCHED",
            )

        scenic_id = str(scenic.get("id") or "")
        scenic_name = str(scenic.get("scenicName") or input_data.scenic_name)
        logger.info(
            "event=scenic_resolved trace_id=%s scenic_name=%s scenic_id=%s",
            trace_id,
            scenic_name,
            scenic_id,
        )

        tickets = ticketing_client.list_tickets(scenic_id)
        logger.info(
            "event=ticket_candidates_loaded trace_id=%s scenic_id=%s ticket_count=%s requested_ticket_type=%s date_filter_applied=false",
            trace_id,
            scenic_id,
            len(tickets),
            input_data.ticket_type,
        )

        # 当前后端 visit_date 仍是临时设定，本阶段不将其作为严格过滤条件。
        matched_tickets = [ticket for ticket in tickets if _match_ticket_type(ticket, input_data.ticket_type)]

        logger.info(
            "event=ticket_filter trace_id=%s scenic_id=%s requested_ticket_type=%s candidate_count=%s filtered_count=%s date_filter_applied=false",
            trace_id,
            scenic_id,
            input_data.ticket_type,
            len(tickets),
            len(matched_tickets),
        )

        if not matched_tickets:
            error_code = "TICKET_TYPE_NOT_MATCHED" if input_data.ticket_type else "TICKET_NOT_FOUND"
            message = "未找到符合条件的票种" if input_data.ticket_type else "当前景区暂无可查询票种"
            return ToolResult(
                success=False,
                data={},
                message=message,
                error_code=error_code,
            )

        items: list[dict] = []
        total_stock = 0
        for ticket in matched_tickets:
            ticket_id = str(ticket.get("id") or ticket.get("ticketId") or "")
            if not ticket_id:
                continue
            stock_payload = ticketing_client.get_stock(ticket_id)
            stock = int(stock_payload.get("stock") or 0)
            total_stock += stock
            items.append(
                {
                    "ticket_id": int(ticket_id),
                    "ticket_name": str(ticket.get("ticketName") or ""),
                    "ticket_type": str(ticket.get("ticketType") or ""),
                    "visit_date": str(ticket.get("visitDate") or ""),
                    "stock": stock,
                }
            )

        logger.info(
            "event=stock_aggregated trace_id=%s scenic_id=%s item_count=%s total_stock=%s has_available=%s",
            trace_id,
            scenic_id,
            len(items),
            total_stock,
            total_stock > 0,
        )

        if not items:
            return ToolResult(
                success=False,
                data={},
                message="未找到可查询库存的票种",
                error_code="TICKET_NOT_FOUND",
            )

        data = {
            "scenic_name": scenic_name,
            "scenic_id": scenic_id,
            "date": input_data.date,
            "ticket_type": input_data.ticket_type,
            "time_range": input_data.time_range,
            "items": items,
            "total_stock": total_stock,
            "has_available": total_stock > 0,
        }
        return ToolResult(success=True, data=data, message="success")
    except TicketingIntegrationError as exc:
        return ToolResult(success=False, data={}, message=exc.message, error_code=exc.code)
