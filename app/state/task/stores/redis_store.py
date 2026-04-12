"""Redis 持久化实现：负责 TaskState 的最小读写与序列化。"""

import json
from typing import Any

from app.common.config import settings
from app.state.task.models import TaskState


class RedisTaskStateStore:
    """仅封装 TaskState 与 Redis 的映射，不暴露给主链直接使用。"""

    def _build_key(self, session_id: str) -> str:
        return f"{settings.task_state_redis_key_prefix}:{session_id}"

    @staticmethod
    def _get_redis_client() -> Any:
        try:
            import redis  # type: ignore
        except ImportError as exc:
            raise RuntimeError("redis package is required for TaskState store") from exc
        return redis.Redis.from_url(settings.redis_url, decode_responses=True)

    def load(self, session_id: str) -> TaskState | None:
        client = self._get_redis_client()
        raw = client.get(self._build_key(session_id))
        if not raw:
            return None
        data = json.loads(raw)
        return TaskState.model_validate(data)

    def save(self, session_id: str, state: TaskState) -> None:
        client = self._get_redis_client()
        payload = json.dumps(state.model_dump(), ensure_ascii=False)
        client.setex(
            self._build_key(session_id),
            settings.assistant_session_ttl_seconds,
            payload,
        )

