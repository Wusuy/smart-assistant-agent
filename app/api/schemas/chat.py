from pydantic import BaseModel, Field


class ChatRequest(BaseModel):
    session_id: str = Field(..., min_length=1)
    user_id: str = Field(..., min_length=1)
    message: str = Field(..., min_length=1)
    auth_token: str | None = None


class ChatResponse(BaseModel):
    session_id: str
    reply: str
    task_type: str
    task_stage: str
    trace_id: str
