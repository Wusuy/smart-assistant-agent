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


task_state_service = TaskStateService()


