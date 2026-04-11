from fastapi import APIRouter

from app.api.schemas.chat import ChatRequest, ChatResponse
from app.orchestration.runtime.chat_runtime import chat_runtime

router = APIRouter(prefix="/api/assistant", tags=["assistant"])


@router.post("/chat", response_model=ChatResponse)
async def chat(request: ChatRequest) -> ChatResponse:
    return chat_runtime.handle(request)
