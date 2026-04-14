"""History 服务层：统一管理最近若干轮消息读写。"""

from datetime import datetime, timezone

from app.common.config import settings
from app.state.history.models import HistoryMessage
from app.state.history.stores.redis_store import RedisHistoryStateStore


class HistoryStateService:
    """封装 History 生命周期，不向上层暴露 Redis 细节。"""

    def __init__(self, store: RedisHistoryStateStore | None = None):
        self._store = store or RedisHistoryStateStore()

    @staticmethod
    def _utc_now_iso() -> str:
        return datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")

    def load_recent_messages(self, session_id: str, limit: int | None = None) -> list[HistoryMessage]:
        final_limit = max(1, limit or settings.assistant_history_max_messages)
        return self._store.load_recent_messages(session_id=session_id, limit=final_limit)

    def append_message(self, session_id: str, role: str, content: str) -> None:
        message = HistoryMessage(
            role=role,
            content=content,
            created_at=self._utc_now_iso(),
        )
        self._store.append_message(
            session_id=session_id,
            message=message,
            max_messages=settings.assistant_history_max_messages,
        )


history_state_service = HistoryStateService()

