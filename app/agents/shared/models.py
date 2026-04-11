from pydantic import BaseModel, Field


class AgentRequest(BaseModel):
    session_id: str
    user_id: str
    user_message: str
    auth_token: str | None = None
    task_type: str | None = None
    task_stage: str | None = None
    state: dict = Field(default_factory=dict)


class AgentDecision(BaseModel):
    agent_name: str
    task_type: str
    task_stage: str


class AgentResult(BaseModel):
    agent_name: str
    task_type: str
    task_stage: str
    reply_draft: str
    facts: dict = Field(default_factory=dict)
