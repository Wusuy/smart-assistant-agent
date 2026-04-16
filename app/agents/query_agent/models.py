"""本文件用于定义 Query Agent 的共享协议模型。"""

from pydantic import BaseModel


class QueryIntent(BaseModel):
    """Query 意图模型：允许先宽接收，再由 spec 约束具体参数。"""

    query_kind: str
    scenic_name: str | None = None
    date: str | None = None
    ticket_type: str | None = None
    time_range: str | None = None
    order_no: str | None = None

