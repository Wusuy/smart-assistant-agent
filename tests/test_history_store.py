"""本文件用于验证 History Redis Store 的最小读写与裁剪行为。"""

from app.state.history.models import HistoryMessage
from app.state.history.stores.redis_store import RedisHistoryStateStore


class _FakeRedisClient:
    def __init__(self):
        self.values: dict[str, list[str]] = {}

    def lrange(self, key: str, start: int, end: int) -> list[str]:
        items = self.values.get(key, [])
        size = len(items)
        real_start = max(0, size + start) if start < 0 else start
        real_end = size + end + 1 if end < 0 else end + 1
        return items[real_start:real_end]

    def rpush(self, key: str, payload: str) -> None:
        self.values.setdefault(key, []).append(payload)

    def ltrim(self, key: str, start: int, end: int) -> None:
        items = self.values.get(key, [])
        size = len(items)
        real_start = max(0, size + start) if start < 0 else start
        real_end = size + end + 1 if end < 0 else end + 1
        self.values[key] = items[real_start:real_end]

    def expire(self, key: str, ttl: int) -> None:
        _ = (key, ttl)


def _msg(role: str, content: str, created_at: str) -> HistoryMessage:
    return HistoryMessage(role=role, content=content, created_at=created_at)


def test_append_and_load_recent_messages(monkeypatch):
    store = RedisHistoryStateStore()
    fake_client = _FakeRedisClient()
    monkeypatch.setattr(store, "_get_redis_client", lambda: fake_client)

    session_id = "h-1"
    store.append_message(session_id, _msg("user", "你好", "2026-04-12T08:00:00Z"), max_messages=6)
    store.append_message(session_id, _msg("assistant", "你好，请问有什么可以帮你？", "2026-04-12T08:00:01Z"), max_messages=6)

    history = store.load_recent_messages(session_id, limit=6)

    assert len(history) == 2
    assert history[0].role == "user"
    assert history[1].role == "assistant"


def test_history_trim_keeps_latest_n(monkeypatch):
    store = RedisHistoryStateStore()
    fake_client = _FakeRedisClient()
    monkeypatch.setattr(store, "_get_redis_client", lambda: fake_client)

    session_id = "h-2"
    for idx in range(5):
        store.append_message(
            session_id,
            _msg("user", f"m-{idx}", f"2026-04-12T08:00:0{idx}Z"),
            max_messages=3,
        )

    history = store.load_recent_messages(session_id, limit=10)

    assert [item.content for item in history] == ["m-2", "m-3", "m-4"]

