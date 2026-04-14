"""Redis 持久化实现：负责最近消息列表的读写与裁剪。"""

import json
from typing import Any

from app.common.config import settings
from app.state.history.models import HistoryMessage


class RedisHistoryStateStore:
    """仅处理 history 与 Redis 的映射，不暴露给主链直接使用。"""

    def _build_key(self, session_id: str) -> str:
        return f"{settings.history_state_redis_key_prefix}:{session_id}"

    @staticmethod
    def _get_redis_client() -> Any:
        try:
            import redis  # type: ignore
        except ImportError as exc:
            raise RuntimeError("redis package is required for History store") from exc
        return redis.Redis.from_url(settings.redis_url, decode_responses=True)

    def load_recent_messages(self, session_id: str, limit: int) -> list[HistoryMessage]:
        client = self._get_redis_client()
        raw_items = client.lrange(self._build_key(session_id), -limit, -1)
        messages: list[HistoryMessage] = []
        for raw in raw_items:
            data = json.loads(raw)
            messages.append(HistoryMessage.model_validate(data))
        return messages

    def append_message(self, session_id: str, message: HistoryMessage, max_messages: int) -> None:
        client = self._get_redis_client()
        key = self._build_key(session_id)
        payload = json.dumps(message.model_dump(), ensure_ascii=False)
        client.rpush(key, payload)
        client.ltrim(key, -max_messages, -1)
        client.expire(key, settings.assistant_session_ttl_seconds)

