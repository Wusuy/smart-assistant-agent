from app.tools.implementations import query_order_status, query_ticket_inventory, query_all_orders


TOOL_REGISTRY = {
	"query_ticket_inventory": query_ticket_inventory,
	"query_order_status": query_order_status,
	"query_all_orders": query_all_orders,
}