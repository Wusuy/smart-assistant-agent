"""TaskState 服务层：主链只通过该层读写状态。"""

from app.state.task.models import TaskState
from app.state.task.stores.redis_store import RedisTaskStateStore


class TaskStateService:
    """封装 TaskState 生命周期，不向上层暴露 Redis 细节。"""

    def __init__(self, store: RedisTaskStateStore | None = None):
        self._store = store or RedisTaskStateStore()

    def init_task_state(self, session_id: str) -> TaskState:
        state = TaskState()
        self.save_task_state(session_id, state)
        return state

    def load_task_state(self, session_id: str) -> TaskState:
        state = self._store.load(session_id)
        if state is None:
            return self.init_task_state(session_id)
        return state

    def save_task_state(self, session_id: str, state: TaskState) -> None:
        self._store.save(session_id, state)

    def get_slots(self, session_id: str) -> dict:
        """读取当前会话的 slots 快照。"""
        return self.load_task_state(session_id).slots

    def merge_slots(self, session_id: str, new_slots: dict) -> TaskState:
        """按最小规则合并 slots：新值非空覆盖、空值保留旧值。"""
        state = self.load_task_state(session_id)
        merged = dict(state.slots)

        for key, value in new_slots.items():
            if value is None:
                continue
            if isinstance(value, str) and value.strip() == "":
                continue
            merged[key] = value

        state.slots = merged
        self.save_task_state(session_id, state)
        return state


task_state_service = TaskStateService()


