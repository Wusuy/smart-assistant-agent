"""本文件用于定义最小会话历史消息模型。"""

from pydantic import BaseModel, Field


class HistoryMessage(BaseModel):
    role: str
    content: str
    created_at: str


class HistoryState(BaseModel):
    messages: list[HistoryMessage] = Field(default_factory=list)

