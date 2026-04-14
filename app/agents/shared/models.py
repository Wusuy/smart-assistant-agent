"""本文件用于定义 Agent 间共享的最小结构化协议模型。

本文件的作用是约束主链请求、决策与结果的字段形态，
确保 Main Agent、SubAgent、编排层和回复层按统一对象协作。
"""

from typing import Literal

from pydantic import BaseModel, Field


class AgentRequest(BaseModel):
    trace_id: str
    session_id: str
    user_id: str
    user_message: str
    auth_token: str | None = None
    task_type: str | None = None
    task_stage: str | None = None
    state: dict = Field(default_factory=dict)
    history: list[dict] = Field(default_factory=list)


class AgentDecision(BaseModel):
    agent_name: Literal["knowledge", "query", "booking", "planning", "main"]
    task_type: str
    task_stage: str
    needs_clarification: bool = False
    clarification_prompt: str | None = None
    decision_source: str = "llm"


class AgentResult(BaseModel):
    trace_id: str | None = None
    agent_name: str
    task_type: str
    task_stage: str
    reply_draft: str
    facts: dict = Field(default_factory=dict)