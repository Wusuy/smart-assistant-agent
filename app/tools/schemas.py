"""本文件用于定义 Query 工具的输入输出结构。"""

from pydantic import BaseModel, Field


class QueryTicketInventoryInput(BaseModel):
    trace_id: str | None = None
    scenic_name: str = Field(..., min_length=1)
    date: str = Field(..., min_length=1)
    ticket_type: str | None = None
    time_range: str | None = None


class ToolResult(BaseModel):
    success: bool
    data: dict = Field(default_factory=dict)
    message: str = ""
    error_code: str | None = None

