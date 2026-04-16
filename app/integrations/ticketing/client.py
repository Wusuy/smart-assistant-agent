"""本文件用于实现票务后端查询接口的适配客户端。"""

import logging

import httpx

from app.common.config import settings

logger = logging.getLogger(__name__)


class TicketingIntegrationError(RuntimeError):
    """票务接口调用错误。"""

    def __init__(self, code: str, message: str):
        super().__init__(message)
        self.code = code
        self.message = message


class TicketingClient:
    """只负责 HTTP 调用与响应解析，不处理业务匹配策略。"""

    def _build_url(self, path: str) -> str:
        return f"{settings.ticket_api_base_url.rstrip('/')}{path}"

    def _get(self, path: str, params: dict | None = None, headers: dict | None = None) -> dict:
        try:
            response = httpx.get(
                self._build_url(path),
                params=params,
                headers=headers,
                timeout=settings.ticket_api_timeout,
            )
            response.raise_for_status()
        except httpx.TimeoutException as exc:
            raise TicketingIntegrationError("INTEGRATION_TIMEOUT", "票务接口调用超时") from exc
        except httpx.RequestError as exc:
            raise TicketingIntegrationError("INTEGRATION_REQUEST_ERROR", "票务接口请求失败") from exc

        body = response.json()
        if not isinstance(body, dict):
            raise TicketingIntegrationError("INTEGRATION_BAD_RESPONSE", "票务接口返回格式错误")

        code = body.get("code")
        
        logger.info(
            "票务接口调用: path=%s, http_status=%s, body=%s",
            path,
            response.status_code,
            body,
        )
        
        if code not in (1, 200):
            raise TicketingIntegrationError(
                code=f"INTEGRATION_{code}",
                message=str(body.get("msg") or body.get("message") or "票务接口调用失败"),
            )
        return body

    def list_scenics(self) -> list[dict]:
        body = self._get("/api/scenic/list")
        data = body.get("data")
        if not isinstance(data, list):
            raise TicketingIntegrationError("INTEGRATION_BAD_SCENIC_DATA", "景区列表数据格式错误")
        return data

    def list_tickets(self, scenic_id: str) -> list[dict]:
        body = self._get("/api/ticket/list", params={"scenicId": scenic_id})
        data = body.get("data")
        if not isinstance(data, list):
            raise TicketingIntegrationError("INTEGRATION_BAD_TICKET_DATA", "票种列表数据格式错误")
        return data

    def get_stock(self, ticket_id: str) -> dict:
        body = self._get(f"/api/stock/{ticket_id}")
        data = body.get("data")
        if not isinstance(data, dict):
            raise TicketingIntegrationError("INTEGRATION_BAD_STOCK_DATA", "库存数据格式错误")
        return data

    def get_order_status(self, order_no: str, auth_token: str) -> dict:
        if not auth_token:
            raise TicketingIntegrationError("AUTH_REQUIRED", "请先登录后再查询订单状态。")

        headers = {"Authorization": f"Bearer {auth_token}"}
        body = self._get(f"/api/order/{order_no}", headers=headers)
        data = body.get("data")
        if not isinstance(data, dict):
            raise TicketingIntegrationError("INTEGRATION_BAD_ORDER_DATA", "订单数据格式错误")
        return data

    def get_all_orders(self, auth_token: str) -> list[dict]:
        if not auth_token:
            raise TicketingIntegrationError("AUTH_REQUIRED", "请先登录后再查询订单列表。")

        headers = {"Authorization": f"Bearer {auth_token}"}
        body = self._get("/api/order/my", headers=headers)
        data = body.get("data")
        if not isinstance(data, list):
            raise TicketingIntegrationError("INTEGRATION_BAD_ORDER_DATA", "订单列表数据格式错误")
        return data



ticketing_client = TicketingClient()