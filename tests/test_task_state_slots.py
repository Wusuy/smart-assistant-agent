"""本文件用于验证 TaskState slots 的最小合并能力。"""

from app.state.task.models import TaskState
from app.state.task.service import TaskStateService


class _InMemoryTaskStore:
    def __init__(self):
        self.data: dict[str, TaskState] = {}

    def load(self, session_id: str) -> TaskState | None:
        return self.data.get(session_id)

    def save(self, session_id: str, state: TaskState) -> None:
        self.data[session_id] = state


def test_merge_slots_keeps_old_and_adds_new_fields():
    store = _InMemoryTaskStore()
    service = TaskStateService(store=store)  # type: ignore[arg-type]
    session_id = "s-slots-1"

    state = service.load_task_state(session_id)
    state.slots = {"scenic_name": "西湖", "date": "2026-04-13"}
    service.save_task_state(session_id, state)

    merged = service.merge_slots(session_id, {"ticket_type": "成人票"})

    assert merged.slots == {
        "scenic_name": "西湖",
        "date": "2026-04-13",
        "ticket_type": "成人票",
    }


def test_merge_slots_does_not_override_with_empty_values():
    store = _InMemoryTaskStore()
    service = TaskStateService(store=store)  # type: ignore[arg-type]
    session_id = "s-slots-2"

    state = service.load_task_state(session_id)
    state.slots = {"scenic_name": "西湖", "date": "2026-04-13"}
    service.save_task_state(session_id, state)

    merged = service.merge_slots(session_id, {"scenic_name": "", "date": None, "time_range": "上午"})

    assert merged.slots == {
        "scenic_name": "西湖",
        "date": "2026-04-13",
        "time_range": "上午",
    }
    assert isinstance(merged.slots, dict)

